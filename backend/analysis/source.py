"""Turns Python text into a syntax tree and answers questions about it. The code is never run."""

import ast
import io
import tokenize
import warnings
from collections.abc import Iterator
from functools import cached_property

Function = ast.FunctionDef | ast.AsyncFunctionDef
SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


class SourceFile:
    def __init__(self, text: str):
        """Raises SyntaxError or ValueError when the text is not valid Python."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # Python warns about odd code here; the rules report it better
            self.tree = ast.parse(text)
        self.nodes = list(ast.walk(self.tree))
        self.parents = {child: node for node in self.nodes for child in ast.iter_child_nodes(node)}
        self.functions = [n for n in self.nodes if isinstance(n, Function)]
        self.comment_lines, self.code_lines = _read_lines(text)

    @cached_property
    def imports(self) -> dict[str, str]:
        """Short name -> full name, so that "from os import system" is recognised as os.system."""
        names = {}
        for node in self.nodes:
            if isinstance(node, ast.Import):
                names |= {a.asname or a.name.split(".")[0]: a.name if a.asname else a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                names |= {a.asname or a.name: f"{node.module}.{a.name}" for a in node.names}
        return names

    def full_name(self, node: ast.AST) -> str:
        """"os.path.join" for a chain of names, or "" for anything else."""
        parts = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if not isinstance(node, ast.Name):
            return ""
        return ".".join([self.imports.get(node.id, node.id), *reversed(parts)])

    def calls(self) -> Iterator[tuple[ast.Call, str]]:
        for node in self.nodes:
            if isinstance(node, ast.Call):
                yield node, self.full_name(node.func)

    def ancestors(self, node: ast.AST) -> Iterator[ast.AST]:
        while node in self.parents:
            node = self.parents[node]
            yield node

    def scope_of(self, node: ast.AST) -> ast.AST:
        """The function around a node, or the whole module."""
        return next((a for a in self.ancestors(node) if isinstance(a, Function)), self.tree)

    def values_of(self, name: ast.Name) -> list[ast.expr]:
        """What a variable is set to inside its own function."""
        values = []
        for node in walk_own(self.scope_of(name)):
            targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
            sets_variable = any(isinstance(t, ast.Name) and t.id == name.id for t in targets)
            if sets_variable and isinstance(node, ast.Assign | ast.AnnAssign | ast.AugAssign) and node.value:
                values.append(node.value)
        return values


def walk_own(scope: ast.AST) -> Iterator[ast.AST]:
    """Like ast.walk, but does not enter functions and classes defined inside."""
    waiting = list(ast.iter_child_nodes(scope))
    while waiting:
        node = waiting.pop()
        yield node
        if not isinstance(node, SCOPES):
            waiting.extend(ast.iter_child_nodes(node))


def is_text(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def _read_lines(text: str) -> tuple[set[int], set[int]]:
    """Line numbers that contain a comment, and line numbers that contain code."""
    layout = {tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER}
    comments, code = set(), set()
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            comments.add(token.start[0])
        elif token.type not in layout:
            code.update(range(token.start[0], token.end[0] + 1))
    return comments, code
