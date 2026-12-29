"""High-level metadata-driven demo data engine."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from demostackkit.seeder.dynamic.coverage import CoverageReport
from demostackkit.seeder.dynamic.discovery import DocTypeDiscovery, DiscoveryResult
from demostackkit.seeder.dynamic.executor import DynamicDocumentExecutor, ExecutionRecord
from demostackkit.seeder.dynamic.field_generator import GenerationContext
from demostackkit.seeder.dynamic.metadata import DocTypeInfo, MetadataProvider
from dataclasses import dataclass
from typing import Any

from demostackkit.seeder.dynamic.coverage import CoverageReport
from demostackkit.seeder.dynamic.discovery import DocTypeDiscovery, DiscoveryResult
from demostackkit.seeder.dynamic.executor import DynamicDocumentExecutor, ExecutionRecord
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
        for group in discovery.plan.ordered_groups:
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
