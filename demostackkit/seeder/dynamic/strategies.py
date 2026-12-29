"""Pluggable DocType-specific generation strategies."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, Protocol, runtime_checkable

from demostackkit.seeder.dynamic.field_generator import GenerationContext
from demostackkit.seeder.dynamic.metadata import DocTypeInfo


@runtime_checkable
class DocTypeStrategy(Protocol):
    """A business-aware strategy; Frappe remains the final validation authority."""

    def supports(self, doctype: str, metadata: DocTypeInfo) -> bool: ...

    def dependencies(self, metadata: DocTypeInfo) -> list[str]: ...

    def generate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> dict[str, Any]: ...

    def validate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> None: ...


class StrategyRegistry:
    """Select the first registered strategy supporting a DocType."""

    def __init__(self, strategies: Iterable[DocTypeStrategy] = ()):
        self._strategies: list[DocTypeStrategy] = list(strategies)

    def register(self, strategy: DocTypeStrategy) -> None:
        self._strategies.insert(0, strategy)

    def resolve(self, doctype: str, metadata: DocTypeInfo) -> DocTypeStrategy | None:
        return next(
            (strategy for strategy in self._strategies if strategy.supports(doctype, metadata)),
            None,
        )

    def dependencies(self, doctype: str, metadata: DocTypeInfo) -> list[str]:
        strategy = self.resolve(doctype, metadata)
        return strategy.dependencies(metadata) if strategy else []

    def generate(
        self,
        doctype: str,
        metadata: DocTypeInfo,
        values: dict[str, Any],
        context: GenerationContext,
    ) -> dict[str, Any]:
        strategy = self.resolve(doctype, metadata)
        if not strategy:
            return values
        generated = strategy.generate(metadata, dict(values), context)
        merged = dict(values)
        merged.update(generated)
        strategy.validate(metadata, merged, context)
        return merged
