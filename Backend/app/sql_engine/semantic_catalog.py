"""Semantic Catalog — organisation-level business layer.

Allows organisations to define:
* Business names / synonyms for technical tables/columns
* KPIs with SQL formulas
* Metrics and dimensions with formatting
* Calculated fields

The SQL Generator consults this catalog before generating SQL to translate
business terms into their canonical technical equivalents.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any
from uuid import UUID

from app.core.logging import get_logger
from app.sql_engine.types import (
    BusinessDefinition,
    CalculatedField,
    Dimension,
    KPI,
    Metric,
    SemanticCatalog,
)

logger = get_logger(__name__)


class SemanticCatalogStore:
    """Persistent + in-memory semantic catalog per organisation.

    In production this would be backed by Postgres (or the tenant's DB).
    Here we keep a simple file + memory hybrid for portability.
    """

    def __init__(self, storage_path: str = ".sql_engine/catalogs") -> None:
        import os
        self._path = os.path.abspath(storage_path)
        os.makedirs(self._path, exist_ok=True)
        self._memory: dict[UUID, SemanticCatalog] = {}

    # ------------------------------------------------------------------ #
    # CRUD
    # ------------------------------------------------------------------ #

    def get(self, organization_id: UUID) -> SemanticCatalog:
        if organization_id not in self._memory:
            self._memory[organization_id] = self._load(organization_id)
        return self._memory[organization_id]

    def upsert(self, catalog: SemanticCatalog) -> None:
        catalog.updated_at = datetime.utcnow()
        catalog.version += 1
        self._memory[catalog.organization_id] = catalog
        self._save(catalog)

    # ------------------------------------------------------------------ #
    # Business term resolution (used by the planner/generator)
    # ------------------------------------------------------------------ #

    def resolve_table(self, organization_id: UUID, business_term: str) -> str | None:
        """Map a business term to its canonical qualified table name."""
        cat = self.get(organization_id)
        # Direct alias
        if business_term in cat.table_aliases:
            return cat.table_aliases[business_term]
        # Fuzzy match on business_definitions
        for tech, bd in cat.business_definitions.items():
            if bd.business_name.lower() == business_term.lower() or \
               business_term.lower() in [s.lower() for s in bd.synonyms]:
                return tech
        return None

    def resolve_column(self, organization_id: UUID, table_name: str, business_term: str) -> str | None:
        """Map a business term to its canonical qualified column name."""
        cat = self.get(organization_id)
        if business_term in cat.column_aliases:
            return cat.column_aliases[business_term]
        for tech, bd in cat.business_definitions.items():
            if tech.startswith(table_name + "."):
                col = tech.split(".", 1)[1]
                if bd.business_name.lower() == business_term.lower() or \
                   business_term.lower() in [s.lower() for s in bd.synonyms]:
                    return tech
        return None

    def get_kpi(self, organization_id: UUID, name: str) -> "KPI | None":
        cat = self.get(organization_id)
        return cat.kpis.get(name)

    def get_metric(self, organization_id: UUID, name: str) -> "Metric | None":
        cat = self.get(organization_id)
        return cat.metrics.get(name)

    def get_dimension(self, organization_id: UUID, name: str) -> "Dimension | None":
        cat = self.get(organization_id)
        return cat.dimensions.get(name)

    def get_calculated_field(self, organization_id: UUID, name: str) -> "CalculatedField | None":
        cat = self.get(organization_id)
        return cat.calculated_fields.get(name)

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #

    def _catalog_path(self, org_id: UUID) -> str:
        import os
        return os.path.join(self._path, f"{org_id}.json")

    def _load(self, org_id: UUID) -> SemanticCatalog:
        import os
        path = self._catalog_path(org_id)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return self._deserialize(data, org_id)
            except Exception as exc:  # noqa: BLE001
                logger.warning("catalog.load_failed", org_id=str(org_id), error=str(exc))
        return SemanticCatalog(organization_id=org_id)

    def _save(self, catalog: SemanticCatalog) -> None:
        import os
        path = self._catalog_path(catalog.organization_id)
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self._serialize(catalog), f, indent=2, default=str)
        except Exception as exc:  # noqa: BLE001
            logger.warning("catalog.save_failed", org_id=str(catalog.organization_id), error=str(exc))

    def _serialize(self, cat: SemanticCatalog) -> dict[str, Any]:
        return {
            "organization_id": str(cat.organization_id),
            "business_definitions": {
                k: {
                    "technical_name": v.technical_name,
                    "business_name": v.business_name,
                    "description": v.description,
                    "synonyms": v.synonyms,
                }
                for k, v in cat.business_definitions.items()
            },
            "kpis": {k: self._serialize_kpi(v) for k, v in cat.kpis.items()},
            "metrics": {k: self._serialize_metric(v) for k, v in cat.metrics.items()},
            "dimensions": {k: self._serialize_dimension(v) for k, v in cat.dimensions.items()},
            "calculated_fields": {k: self._serialize_calc(v) for k, v in cat.calculated_fields.items()},
            "synonyms": cat.synonyms,
            "table_aliases": cat.table_aliases,
            "column_aliases": cat.column_aliases,
            "version": cat.version,
            "updated_at": cat.updated_at.isoformat(),
        }

    def _deserialize(self, data: dict[str, Any], org_id: UUID) -> SemanticCatalog:
        cat = SemanticCatalog(organization_id=org_id)
        for k, v in data.get("business_definitions", {}).items():
            cat.business_definitions[k] = BusinessDefinition(**v)
        for k, v in data.get("kpis", {}).items():
            cat.kpis[k] = KPI(**v)
        for k, v in data.get("metrics", {}).items():
            cat.metrics[k] = Metric(**v)
        for k, v in data.get("dimensions", {}).items():
            cat.dimensions[k] = Dimension(**v)
        for k, v in data.get("calculated_fields", {}).items():
            cat.calculated_fields[k] = CalculatedField(**v)
        cat.synonyms = data.get("synonyms", {})
        cat.table_aliases = data.get("table_aliases", {})
        cat.column_aliases = data.get("column_aliases", {})
        cat.version = data.get("version", 1)
        if "updated_at" in data:
            cat.updated_at = datetime.fromisoformat(data["updated_at"])
        return cat

    @staticmethod
    def _serialize_kpi(k: "KPI") -> dict[str, Any]:
        return {
            "name": k.name,
            "formula": k.formula,
            "description": k.description,
            "unit": k.unit,
            "dimensions": k.dimensions,
            "filters": k.filters,
            "owner": k.owner,
            "tags": k.tags,
        }

    @staticmethod
    def _serialize_metric(m: "Metric") -> dict[str, Any]:
        return {
            "name": m.name,
            "expression": m.expression,
            "description": m.description,
            "data_type": m.data_type,
            "format": m.format,
            "synonyms": m.synonyms,
        }

    @staticmethod
    def _serialize_dimension(d: "Dimension") -> dict[str, Any]:
        return {
            "name": d.name,
            "column": d.column,
            "description": d.description,
            "hierarchy": d.hierarchy,
            "synonyms": d.synonyms,
        }

    @staticmethod
    def _serialize_calc(c: "CalculatedField") -> dict[str, Any]:
        return {
            "name": c.name,
            "expression": c.expression,
            "description": c.description,
            "data_type": c.data_type,
            "depends_on": c.depends_on,
        }


# Singleton
_catalog_store: SemanticCatalogStore | None = None


def get_semantic_catalog() -> SemanticCatalogStore:
    global _catalog_store
    if _catalog_store is None:
        _catalog_store = SemanticCatalogStore()
    return _catalog_store