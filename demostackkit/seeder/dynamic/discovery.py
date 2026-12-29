"""High-level DocType discovery and dependency-plan service."""

from __future__ import annotations

from dataclasses import dataclass

from demostackkit.seeder.dynamic.classifier import DocTypeCategory, DocTypeClassifier
from demostackkit.seeder.dynamic.dependency import Dependency, DependencyResolver
from demostackkit.seeder.dynamic.graph import DependencyPlan, DependencyPlanner
from demostackkit.seeder.dynamic.metadata import DocTypeInfo, MetadataProvider


@dataclass(frozen=True)
class DiscoveryResult:
    doctypes: tuple[DocTypeInfo, ...]
    dependencies: tuple[Dependency, ...]
    plan: DependencyPlan
    categories: dict[str, DocTypeCategory]


class DocTypeDiscovery:
    def __init__(self, provider: MetadataProvider, classifier: DocTypeClassifier | None = None):
        self.provider = provider
        self.classifier = classifier or DocTypeClassifier()
        self.resolver = DependencyResolver(provider)
        self.planner = DependencyPlanner()

    def discover(self, roots: list[str]) -> DiscoveryResult:
        if not roots:
            raise ValueError("At least one root DocType is required")
        available = set(self.provider.list_doctypes())
        missing = sorted(set(roots) - available)
        if missing:
            raise ValueError(f"Unknown DocType(s): {', '.join(missing)}")
        edges = self.resolver.recursive(roots)
        plan = self.planner.build(roots, edges)
        infos = tuple(self.provider.get_doctype(name) for name in plan.doctypes)
        categories = {info.name: self.classifier.classify(info) for info in infos}
        return DiscoveryResult(infos, tuple(edges), plan, categories)
