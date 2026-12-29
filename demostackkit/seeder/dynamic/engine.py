"""High-level metadata-driven demo data engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from demostackkit.seeder.dynamic.coverage import CoverageReport
from demostackkit.seeder.dynamic.discovery import DiscoveryResult, DocTypeDiscovery
from demostackkit.seeder.dynamic.executor import DynamicDocumentExecutor, ExecutionRecord
from demostackkit.seeder.dynamic.dependency import Dependency
from demostackkit.seeder.dynamic.strategies import StrategyRegistry
from demostackkit.seeder.dynamic.dependency import Dependency
from demostackkit.seeder.dynamic.strategies import StrategyRegistry
from demostackkit.seeder.dynamic.field_generator import GenerationContext
from demostackkit.seeder.dynamic.metadata import DocTypeInfo, MetadataProvider


@dataclass
class EngineResult:
    discovery: DiscoveryResult
    records: tuple[ExecutionRecord, ...]
    coverage: CoverageReport


class DynamicDemoDataEngine:
    """Discover, generate, create and audit a scenario's DocType graph."""

    def __init__(self, provider: MetadataProvider, executor: DynamicDocumentExecutor):
        self.provider = provider
        self.executor = executor
        self.discovery = DocTypeDiscovery(provider)

    def run(
        self,
        roots: list[str],
        context: GenerationContext,
        *,
        root_overrides: dict[str, dict[str, Any]] | None = None,
        strict_coverage: bool = True,
    ) -> EngineResult:
        discovery = self.discovery.discover(roots)
        coverage = CoverageReport()
        created: list[ExecutionRecord] = []
        overrides = root_overrides or {}
        # The discovery graph is intentionally comprehensive for inspection.
        # Only mandatory, static Link prerequisites are executable dependencies.
        execution_edges = self.discovery.resolver.prerequisites(roots)
        if isinstance(self.executor.strategies, StrategyRegistry):
            known = set(self.provider.list_doctypes())
            for info in discovery.doctypes:
                for target in self.executor.strategies.dependencies(info.name, info):
                    if target not in known:
                        raise ValueError(
                            f"Strategy for {info.name} declares missing dependency {target!r}"
                        )
                    target_info = self.provider.get_doctype(target)
                    if target_info.istable or target_info.issingle or target_info.is_virtual:
                        raise ValueError(
                            f"Strategy dependency {target!r} is not a standalone DocType"
                        )
                    execution_edges.append(
                        Dependency(info.name, target, "__strategy__", "strategy", True)
                    )
        execution_plan = self.discovery.planner.build(roots, execution_edges)
        for group in execution_plan.ordered_groups:
            for doctype in group:
                info: DocTypeInfo = self.provider.get_doctype(doctype)
                if info.istable or info.issingle or info.is_virtual:
                    coverage.discovered_doctypes.add(info.name)
                    coverage.created_doctypes.add(info.name)
                    continue
                try:
                    record = self.executor.create(doctype, context, overrides.get(doctype, {}))
                    created.append(record)
                    coverage.mark_created(doctype)
                    coverage.add_doctype(info, record.values)
                except Exception as exc:
                    coverage.errors.append(f"{doctype}: {exc}")
                    if strict_coverage:
                        raise
        if strict_coverage:
            coverage.assert_complete()
        return EngineResult(discovery, tuple(created), coverage)
