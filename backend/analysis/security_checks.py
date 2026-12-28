import ast
import re
from collections.abc import Iterator

from .rules import RawFinding
from .source import SourceFile, is_text

SQL_METHODS = {"execute", "executemany", "executescript", "raw", "read_sql", "read_sql_query"}
SQL_START = re.compile(r"\s*(select|insert|update|delete|with|merge|replace|create|drop|alter)\b", re.IGNORECASE)
SHELL_FUNCTIONS = {"os.system", "os.popen", "subprocess.getoutput", "subprocess.getstatusoutput"}
SUBPROCESS = {f"subprocess.{name}" for name in ("run", "call", "check_call", "check_output", "Popen")}
UNSAFE_LOADERS = {"pickle.load", "pickle.loads", "pickle.Unpickler", "marshal.load", "marshal.loads", "dill.load", "dill.loads"}
SAFE_YAML = {"SafeLoader", "CSafeLoader", "BaseLoader"}
HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "request", "send", "Client", "AsyncClient"}
SECRET_NAME = re.compile(r"password|passwd|secret|api_?key|access_?key|private_?key|auth_?token|access_?token", re.IGNORECASE)
# Whole words only: "otp" must not match "hotpath".
SENSITIVE_NAME = re.compile(r"(^|_)(token|password|passwd|otp|secret|session_?id|nonce|salt|csrf)s?(_|$)", re.IGNORECASE)


def check_security(source: SourceFile) -> Iterator[RawFinding]:
    for call, name in source.calls():
        yield from _check_injection(source, call, name)
        yield from _check_dangerous_calls(source, call, name)
        yield from _check_crypto(call, name)
        yield from _check_random(source, call, name)
    for name, value in _named_values(source):
        yield from _check_secret(name, value)


def _check_injection(source: SourceFile, call: ast.Call, name: str) -> Iterator[RawFinding]:
    if not call.args:
        return
    text = _built_text(source, call.args[0])
    method = call.func.attr if isinstance(call.func, ast.Attribute) else name
    if text and method in SQL_METHODS and SQL_START.match(_fixed_part(text)):
        yield RawFinding("SQL_INJECTION", call.lineno, f"{method}() receives SQL joined with a variable.")
    if text and (name in SHELL_FUNCTIONS or (name in SUBPROCESS and _is_constant(_keyword(call, "shell"), True))):
        yield RawFinding("COMMAND_INJECTION", call.lineno, f"{name}() receives a command joined with a variable.")


def _built_text(source: SourceFile, node: ast.expr) -> ast.expr | None:
    """The expression that joins text with a value, if the argument is one or is a variable set to one."""
    options = source.values_of(node) if isinstance(node, ast.Name) else [node]
    return next((o for o in options if _joins_value(o)), None)


def _joins_value(node: ast.expr) -> bool:
    match node:
        case ast.JoinedStr(values=parts):
            return any(isinstance(p, ast.FormattedValue) and not _is_fixed(p.value) for p in parts)
        case ast.BinOp(left=left, op=ast.Mod(), right=right):
            return _contains_text(left) and not _is_fixed(right)
        case ast.BinOp(left=left, op=ast.Add(), right=right):
            return (_contains_text(left) or _contains_text(right)) and not (_is_fixed(left) and _is_fixed(right))
        case ast.Call(func=ast.Attribute(value=text, attr="format")):
            return is_text(text)
    return False


def _is_fixed(node: ast.expr) -> bool:
    """A literal, or a constant such as TABLE_NAME. A user cannot change these."""
    if isinstance(node, ast.BinOp):
        return _is_fixed(node.left) and _is_fixed(node.right)
    name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else ""
    return isinstance(node, ast.Constant) or name.isupper()


def _contains_text(node: ast.expr) -> bool:
    return any(is_text(n) for n in ast.walk(node))


def _fixed_part(node: ast.expr) -> str:
    """The first piece of fixed text, reading from left to right."""
    pieces = [n for n in ast.walk(node) if is_text(n)]
    return min(pieces, key=lambda n: (n.lineno, n.col_offset)).value if pieces else ""


def _check_dangerous_calls(source: SourceFile, call: ast.Call, name: str) -> Iterator[RawFinding]:
    if name in ("eval", "exec") and call.args and not isinstance(call.args[0], ast.Constant):
        yield RawFinding("CODE_EXECUTION", call.lineno, f"{name}() runs text that is not fixed.")
    if name in UNSAFE_LOADERS:
        yield RawFinding("UNSAFE_LOADING", call.lineno, f"{name}() must only read data you created yourself.")
    # Without the import, "yaml" is a variable, often from ruamel.yaml, where load() is safe.
    if name in ("yaml.load", "yaml.load_all") and "yaml" in source.imports.values():
        loader = _keyword(call, "Loader") or (call.args[1] if len(call.args) > 1 else None)
        if getattr(loader, "attr", getattr(loader, "id", "")) not in SAFE_YAML:
            yield RawFinding("UNSAFE_LOADING", call.lineno, f"{name}() is used without SafeLoader.")
    if name.split(".")[-1] in HTTP_METHODS and _is_constant(_keyword(call, "verify"), False):
        yield RawFinding("TLS_DISABLED", call.lineno, "This request accepts any certificate.")
    if name == "ssl._create_unverified_context":
        yield RawFinding("TLS_DISABLED", call.lineno, "This connection accepts any certificate.")


def _check_crypto(call: ast.Call, name: str) -> Iterator[RawFinding]:
    algorithm = ""
    if name in ("hashlib.md5", "hashlib.sha1"):
        algorithm = name.removeprefix("hashlib.")
    elif name == "hashlib.new" and call.args and is_text(call.args[0]):
        algorithm = call.args[0].value.lower()
    # The programmer says it only identifies data, for example a cache key.
    says_not_security = _is_constant(_keyword(call, "usedforsecurity"), False)
    if algorithm in ("md5", "sha1") and not says_not_security:
        yield RawFinding("WEAK_CRYPTO", call.lineno, f"{algorithm.upper()} should not be used to protect data.")
    if name.endswith((".DES.new", ".DES3.new", ".ARC4.new", "modes.ECB")):
        yield RawFinding("WEAK_CRYPTO", call.lineno, f"{name.removesuffix('.new').split('.')[-1]} should not be used to protect data.")


def _check_random(source: SourceFile, call: ast.Call, name: str) -> Iterator[RawFinding]:
    """The random module is fine for games and tests, so report it only near a name such as "token"."""
    if not name.startswith("random.") or name == "random.SystemRandom":
        return
    names = []
    for node in source.ancestors(call):
        if isinstance(node, ast.Assign):
            names += [source.full_name(t).split(".")[-1] for t in node.targets]
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            names.append(node.name)
            break
    if any(SENSITIVE_NAME.search(n) for n in names):
        yield RawFinding("INSECURE_RANDOM", call.lineno, "A security value depends on predictable randomness.")


def _named_values(source: SourceFile) -> Iterator[tuple[str, ast.expr]]:
    """name = value, settings["name"] = value, {"name": value} and call(name=value)."""
    for node in source.nodes:
        match node:
            case ast.Assign(targets=targets, value=value):
                yield from ((_target_name(t), value) for t in targets)
            case ast.AnnAssign(target=target, value=ast.expr() as value):
                yield _target_name(target), value
            case ast.Dict(keys=keys, values=values):
                yield from ((k.value, v) for k, v in zip(keys, values, strict=True) if is_text(k))
            case ast.keyword(arg=str(name), value=value):
                yield name, value


def _target_name(target: ast.expr) -> str:
    match target:
        case ast.Name(id=name) | ast.Attribute(attr=name) | ast.Subscript(slice=ast.Constant(value=str(name))):
            return name
    return ""


def _check_secret(name: str, value: ast.expr) -> Iterator[RawFinding]:
    if not SECRET_NAME.search(name) or not is_text(value):
        return
    text = value.value
    plain_name, plain_text = _letters(name), _letters(text)
    # PASSWORD_FIELD = "password" names a form field; it is not a secret.
    is_label = bool(plain_text) and (plain_text in plain_name or plain_name in plain_text)
    # "database.password" is the name of a setting.
    is_setting_name = "." in text and SECRET_NAME.search(text)
    is_placeholder = any(c in text for c in " /{}<>%") or "TODO" in text or len(set(text)) == 1
    if len(text) >= 6 and not is_label and not is_setting_name and not is_placeholder:
        # The message must not repeat the secret.
        yield RawFinding("HARDCODED_SECRET", value.lineno, f'"{name}" is set to a fixed text.')


def _letters(text: str) -> str:
    return re.sub("[^a-z]", "", text.lower())


def _keyword(call: ast.Call, name: str) -> ast.expr | None:
    return next((k.value for k in call.keywords if k.arg == name), None)


def _is_constant(node: ast.AST | None, value: bool) -> bool:
    return isinstance(node, ast.Constant) and node.value is value
