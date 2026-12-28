import ast
import builtins
from collections.abc import Iterator

from .rules import RawFinding
from .source import Function, SourceFile, walk_own

TEXT_METHODS = {"strip", "lstrip", "rstrip", "lower", "upper", "capitalize", "title", "casefold", "removeprefix", "removesuffix"}
OPENERS = {"open", "io.open", "zipfile.ZipFile", "tarfile.open", "urllib.request.urlopen", "sqlite3.connect", "socket.socket"}
CHANGING_METHODS = {"remove", "insert", "pop", "popitem", "clear", "discard", "add"}
EVERY_ERROR = {"Exception", "BaseException"}
BUILT_IN_ERRORS = {n for n, v in vars(builtins).items() if isinstance(v, type) and issubclass(v, BaseException)}


def check_bugs(source: SourceFile) -> Iterator[RawFinding]:
    for node in source.nodes:
        if isinstance(node, ast.Compare):
            yield from _check_identity(node)
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            yield from _check_unused_call(source, node.value)
        elif isinstance(node, ast.For):
            yield from _check_loop(source, node)
        elif isinstance(node, ast.ExceptHandler):
            yield from _check_except(source, node)
        elif isinstance(node, Function):
            yield from _check_defaults(source, node)
    for call, name in source.calls():
        if name in OPENERS and _may_stay_open(source, call):
            yield RawFinding("UNCLOSED_RESOURCE", call.lineno, f"The result of {name}() is not closed after an error.")


def _check_identity(compare: ast.Compare) -> Iterator[RawFinding]:
    sides = [compare.left, *compare.comparators]
    for i, operator in enumerate(compare.ops):
        if isinstance(operator, ast.Is | ast.IsNot) and any(_is_plain_value(s) for s in sides[i:i + 2]):
            word = "is" if isinstance(operator, ast.Is) else "is not"
            yield RawFinding("LITERAL_IDENTITY", compare.lineno, f'"{word}" is used with a fixed value.')


def _is_plain_value(node: ast.expr) -> bool:
    """Text or a number. None, True, False and ... exist only once, so "is" works for them."""
    return isinstance(node, ast.Constant) and isinstance(node.value, str | bytes | int | float) and not isinstance(node.value, bool)


def _check_unused_call(source: SourceFile, call: ast.Call) -> Iterator[RawFinding]:
    name = source.full_name(call.func)
    if isinstance(call.func, ast.Attribute) and call.func.attr in TEXT_METHODS:
        yield RawFinding("IGNORED_RESULT", call.lineno, f"The text returned by {call.func.attr}() is not used.")
    if name in BUILT_IN_ERRORS:
        yield RawFinding("FORGOTTEN_RAISE", call.lineno, f"{name} is created but never raised.")


def _check_loop(source: SourceFile, loop: ast.For) -> Iterator[RawFinding]:
    collection = source.full_name(loop.iter)
    if not collection:
        return
    for statement in (n for part in loop.body for n in [part, *walk_own(part)] if isinstance(n, ast.stmt)):
        if _changes(source, statement, collection) and not _leaves_loop_after(source, statement):
            yield RawFinding("CHANGED_WHILE_LOOPING", statement.lineno, f"{collection} changes inside the loop over it.")


def _changes(source: SourceFile, statement: ast.stmt, collection: str) -> bool:
    match statement:
        case ast.Expr(value=ast.Call(func=ast.Attribute(value=target, attr=method))):
            return method in CHANGING_METHODS and source.full_name(target) == collection
        case ast.Delete(targets=targets):
            return any(isinstance(t, ast.Subscript) and source.full_name(t.value) == collection for t in targets)
    return False


def _leaves_loop_after(source: SourceFile, statement: ast.stmt) -> bool:
    """Removing one item and then leaving the loop is safe."""
    parent = source.parents[statement]
    block = next(b for b in (getattr(parent, "body", []), getattr(parent, "orelse", []), getattr(parent, "finalbody", []))
                 if statement in b)
    return any(isinstance(s, ast.Break | ast.Return | ast.Raise) for s in block[block.index(statement) + 1:])


def _check_except(source: SourceFile, handler: ast.ExceptHandler) -> Iterator[RawFinding]:
    caught = source.full_name(handler.type) if handler.type else "Everything"
    if handler.type and caught not in EVERY_ERROR:
        return
    does_nothing = all(isinstance(s, ast.Pass) or (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant)) for s in handler.body)
    is_explained = any(line in source.comment_lines for line in range(handler.lineno, handler.end_lineno + 1))
    if does_nothing and not is_explained:
        yield RawFinding("SILENT_EXCEPT", handler.lineno, f"{caught} is caught and nothing is done.")
    elif not does_nothing and not _reports_error(handler):
        yield RawFinding("BROAD_EXCEPT", handler.lineno, f"{caught} is caught, not a specific error.")


def _reports_error(handler: ast.ExceptHandler) -> bool:
    """The error is raised again, or logged with its details."""
    return any(isinstance(n, ast.Raise)
               or (isinstance(n, ast.Attribute) and n.attr == "exception")
               or (isinstance(n, ast.keyword) and n.arg == "exc_info") for n in ast.walk(handler))


def _check_defaults(source: SourceFile, function: Function) -> Iterator[RawFinding]:
    for default in [*function.args.defaults, *filter(None, function.args.kw_defaults)]:
        is_new_collection = isinstance(default, ast.Call) and source.full_name(default.func) in ("list", "dict", "set")
        if is_new_collection or isinstance(default, ast.List | ast.Dict | ast.Set):
            yield RawFinding("MUTABLE_DEFAULT", default.lineno, f"{function.name}() uses one shared object as a default value.")


def _may_stay_open(source: SourceFile, call: ast.Call) -> bool:
    parent = source.parents[call]
    if isinstance(parent, ast.Attribute):  # open(path).read()
        return True
    if not (isinstance(parent, ast.Assign) and len(parent.targets) == 1 and isinstance(parent.targets[0], ast.Name)):
        return False
    variable = parent.targets[0].id
    uses = [n for n in ast.walk(source.scope_of(call)) if isinstance(n, ast.Name) and n.id == variable and isinstance(n.ctx, ast.Load)]
    return not any(_takes_care(source, use) for use in uses)


def _takes_care(source: SourceFile, use: ast.Name) -> bool:
    """The variable is closed in "finally", used in "with", or handed to other code that may close it."""
    parent = source.parents[use]
    if isinstance(parent, ast.Attribute):
        around = [a for a in source.ancestors(use) if isinstance(a, ast.Try)]
        return parent.attr == "close" and any(_is_inside(source, use, a.finalbody) for a in around)
    only_reads = isinstance(parent, ast.For | ast.comprehension) and parent.iter is use
    return not only_reads


def _is_inside(source: SourceFile, node: ast.AST, block: list[ast.stmt]) -> bool:
    return any(a in block for a in source.ancestors(node))
