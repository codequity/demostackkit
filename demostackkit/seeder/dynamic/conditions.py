"""Safe evaluation of the common Frappe ``mandatory_depends_on`` expression subset."""

from __future__ import annotations

import ast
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
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "doc":
        return values.get(node.attr)
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "doc":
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
        left = _evaluate_node(node.left, values)
        for operator, comparator in zip(node.ops, node.comparators, strict=True):
            right = _evaluate_node(comparator, values)
            if isinstance(operator, ast.Eq):
                matched = left == right
            elif isinstance(operator, ast.NotEq):
                matched = left != right
            elif isinstance(operator, ast.Gt):
                matched = left > right
            elif isinstance(operator, ast.GtE):
                matched = left >= right
            elif isinstance(operator, ast.Lt):
                matched = left < right
            elif isinstance(operator, ast.LtE):
                matched = left <= right
            elif isinstance(operator, ast.In):
                matched = left in right
            elif isinstance(operator, ast.NotIn):
                matched = left not in right
            elif isinstance(operator, ast.Is):
                matched = left is right
            elif isinstance(operator, ast.IsNot):
                matched = left is not right
            else:
                raise ValueError("Unsupported comparison operator")
            if not matched:
                return False
            left = right
        return True
    raise ValueError(f"Unsupported condition expression node: {type(node).__name__}")

