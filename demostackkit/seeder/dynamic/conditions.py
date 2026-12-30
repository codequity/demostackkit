"""Safe evaluation of the common Frappe ``mandatory_depends_on`` expression subset."""

from __future__ import annotations

import ast
import operator as op
import re
from typing import Any


def evaluate_frappe_condition(expression: str, values: dict[str, Any]) -> bool | None:
    """Evaluate simple ``eval:doc.field`` conditions without executing arbitrary code.

    Returns ``None`` for unsupported expressions so Frappe remains the final
    authority for expressions outside this deliberately small safe subset.
    """
    if not expression or not expression.strip() or not expression.strip().startswith("eval:"):
        return None
    source = expression.strip()[5:].strip()
    source = source.replace("!==", "!=").replace("===", "==")
    source = source.replace("&&", " and ").replace("||", " or ")
    source = re.sub(r"!(?!=)", " not ", source).strip()
    try:
        tree = ast.parse(source, mode="eval")
        return bool(_evaluate_node(tree.body, values))
    except (SyntaxError, TypeError, ValueError, KeyError, IndexError):
        return None


def _evaluate_node(node: ast.AST, values: dict[str, Any]) -> Any:
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name) and node.id == "doc":
        return values
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "doc"
    ):
        return values.get(node.attr)
    if (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and node.value.id == "doc"
    ):
        key = _evaluate_node(node.slice, values)
        return values[key]
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        items = [_evaluate_node(item, values) for item in node.elts]
        if isinstance(node, ast.Tuple):
            return tuple(items)
        if isinstance(node, ast.Set):
            return set(items)
        return items
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not bool(_evaluate_node(node.operand, values))
    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            return all(bool(_evaluate_node(item, values)) for item in node.values)
        if isinstance(node.op, ast.Or):
            return any(bool(_evaluate_node(item, values)) for item in node.values)
    if isinstance(node, ast.Compare):
        comparisons = {
            ast.Eq: op.eq,
            ast.NotEq: op.ne,
            ast.Gt: op.gt,
            ast.GtE: op.ge,
            ast.Lt: op.lt,
            ast.LtE: op.le,
            ast.In: lambda left, right: left in right,
            ast.NotIn: lambda left, right: left not in right,
            ast.Is: op.is_,
            ast.IsNot: op.is_not,
        }
        left = _evaluate_node(node.left, values)
        for operator_node, comparator in zip(node.ops, node.comparators, strict=True):
            comparison = comparisons.get(type(operator_node))
            if comparison is None:
                raise ValueError("Unsupported comparison operator")
            right = _evaluate_node(comparator, values)
            if not comparison(left, right):
                return False
            left = right
        return True
    raise ValueError(f"Unsupported condition expression node: {type(node).__name__}")
