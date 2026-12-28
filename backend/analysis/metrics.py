"""Measures a parsed file. Training and the web app both use this code, so they always agree."""

import ast
from dataclasses import dataclass

from .source import SCOPES, Function, SourceFile, is_text, walk_own

DECISIONS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp, ast.comprehension)
LEVELS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try, ast.TryStar, ast.Match)


@dataclass(frozen=True)
class Metrics:
    lines_of_code: int
    functions: int
    classes: int
    imports: int
    calls: int
    total_complexity: int
    max_complexity: int
    max_nesting: int
    longest_function: int
    max_parameters: int
    except_blocks: int
    none_checks: int


def measure(source: SourceFile) -> Metrics:
    def count(*types) -> int:
        return sum(isinstance(n, types) for n in source.nodes)

    def highest(measure_function) -> int:
        return max(map(measure_function, source.functions), default=0)

    return Metrics(
        lines_of_code=len(source.code_lines - _docstring_lines(source)),
        functions=len(source.functions),
        classes=count(ast.ClassDef),
        imports=count(ast.Import, ast.ImportFrom),
        calls=count(ast.Call),
        total_complexity=sum(map(complexity, source.functions)),
        max_complexity=highest(complexity),
        max_nesting=highest(nesting),
        longest_function=highest(length),
        max_parameters=highest(parameters),
        except_blocks=count(ast.ExceptHandler),
        none_checks=sum(isinstance(n, ast.Compare) and any(_is_none(c) for c in n.comparators) for n in source.nodes),
    )


def complexity(function: Function) -> int:
    """Cyclomatic complexity: 1 plus the number of places where the path can split."""
    total = 1
    for node in walk_own(function):
        if isinstance(node, DECISIONS):
            total += 1
        elif isinstance(node, ast.BoolOp):  # "a and b and c" is one node with three values
            total += len(node.values) - 1
        elif isinstance(node, ast.match_case):
            is_default = isinstance(node.pattern, ast.MatchAs) and node.pattern.pattern is None and node.guard is None
            total += not is_default
    return total


def nesting(node: ast.AST, depth: int = 0) -> int:
    """How many control blocks are placed inside each other at the deepest point."""
    deepest = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.stmt | ast.ExceptHandler | ast.match_case) and not isinstance(child, SCOPES):
            adds_level = isinstance(child, LEVELS) and not _is_elif(node, child)
            deepest = max(deepest, nesting(child, depth + adds_level))
    return deepest


def _is_elif(parent: ast.AST, child: ast.AST) -> bool:
    """The tree stores "elif" as an "if" inside "else". Only the column shows the difference."""
    return (isinstance(parent, ast.If) and isinstance(child, ast.If)
            and parent.orelse == [child] and child.col_offset == parent.col_offset)


def length(function: Function) -> int:
    """Lines from "def" to the end, without the docstring."""
    first = function.body[0]
    docstring = first.end_lineno - first.lineno + 1 if _is_docstring(first) else 0
    return function.end_lineno - function.lineno + 1 - docstring


def parameters(function: Function) -> int:
    """Parameters given by position. Keyword-only ones cannot be mixed up, and "self" is not given at all."""
    names = [a.arg for a in function.args.posonlyargs + function.args.args]
    return len(names[1:] if names[:1] in (["self"], ["cls"]) else names)


def _is_none(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


def _is_docstring(node: ast.stmt) -> bool:
    return isinstance(node, ast.Expr) and is_text(node.value)


def _docstring_lines(source: SourceFile) -> set[int]:
    return {line for n in source.nodes if isinstance(n, ast.Expr) and is_text(n.value)
            for line in range(n.lineno, n.end_lineno + 1)}
