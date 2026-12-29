"""Metadata-driven DocType discovery, generation and execution."""

from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer, DocTypeInspection, FieldDiagnostic
from demostackkit.seeder.dynamic.classifier import DocTypeCategory, DocTypeClassifier
from demostackkit.seeder.dynamic.coverage import CoverageReport, FieldCoverage
from demostackkit.seeder.dynamic.dependency import Dependency, DependencyResolver
from demostackkit.seeder.dynamic.discovery import DiscoveryResult, DocTypeDiscovery
from demostackkit.seeder.dynamic.engine import DynamicDemoDataEngine, EngineResult
from demostackkit.seeder.dynamic.erpnext_strategies import (
    ERPNextMasterStrategy,
    default_erpnext_strategies,
)
from demostackkit.seeder.dynamic.executor import (
    DynamicDocumentExecutor,
    ExecutionPolicy,
    ExecutionRecord,
    FrappeDocumentGateway,
)
from demostackkit.seeder.dynamic.field_generator import (
    FieldGeneratorRegistry,
    GenerationContext,
    GenerationResult,
)
from demostackkit.seeder.dynamic.graph import DependencyPlan, DependencyPlanner
from demostackkit.seeder.dynamic.inspection import DocTypeInspector, InspectionResult
from demostackkit.seeder.dynamic.strategies import DocTypeStrategy, StrategyRegistry
from demostackkit.seeder.dynamic.metadata import (
    DocTypeInfo,
    FieldInfo,
    FrappeMetadataProvider,
)

__all__ = [
    "CoverageReport",
    "Dependency",
    "DependencyPlan",
    "DependencyPlanner",
    "DependencyResolver",
    "DiscoveryResult",
    "DocTypeAnalyzer",
    "DocTypeInspection",
    "DocTypeStrategy",
    "FieldDiagnostic",
    "StrategyRegistry",
    "DocTypeCategory",
    "DocTypeClassifier",
    "DocTypeDiscovery",
    "DocTypeInfo",
    "DocTypeInspector",
    "InspectionResult",
    "DynamicDemoDataEngine",
    "DynamicDocumentExecutor",
    "EngineResult",
    "ERPNextMasterStrategy",
    "default_erpnext_strategies",
    "ExecutionPolicy",
    "ExecutionRecord",
    "FieldCoverage",
    "FieldGeneratorRegistry",
    "FieldInfo",
    "FrappeDocumentGateway",
    "FrappeMetadataProvider",
    "GenerationContext",
    "GenerationResult",
]
