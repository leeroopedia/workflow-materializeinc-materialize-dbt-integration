"""
Materialize relation type definitions.

Defines the set of relation types supported by the dbt-materialize adapter,
extending standard dbt relation types with Materialize-specific types such
as Source, SourceTable, Sink, and MaterializedView.
"""

from enum import Enum
from typing import Set


class MaterializeRelationType(str, Enum):
    """Relation types recognized by the Materialize adapter.

    Standard dbt types:
        TABLE: Maps to a materialized view in Materialize (true tables pending).
        VIEW: A standard SQL view.
        CTE: A common table expression (ephemeral).
        EXTERNAL: An external relation reference.
        MATERIALIZED_VIEW: An incrementally maintained materialized view.

    Materialize-specific types:
        SOURCE: A data ingestion endpoint (Kafka, PostgreSQL, etc.).
        SOURCE_TABLE: A subsource table within a source.
        SINK: An output destination (typically Kafka).
    """

    TABLE = "table"
    VIEW = "view"
    CTE = "cte"
    EXTERNAL = "external"
    MATERIALIZED_VIEW = "materialized_view"
    SOURCE = "source"
    SOURCE_TABLE = "source_table"
    SINK = "sink"

    @classmethod
    def materialize_specific_types(cls) -> Set["MaterializeRelationType"]:
        """Return the set of relation types specific to Materialize.

        Returns:
            Set of Materialize-specific relation types.
        """
        return {cls.SOURCE, cls.SOURCE_TABLE, cls.SINK}

    @classmethod
    def indexable_types(cls) -> Set["MaterializeRelationType"]:
        """Return relation types that support index creation.

        Returns:
            Set of relation types that can have indexes.
        """
        return {cls.TABLE, cls.VIEW, cls.MATERIALIZED_VIEW, cls.SOURCE}

    @property
    def is_materialized_view(self) -> bool:
        """Check if this is a materialized view type."""
        return self == MaterializeRelationType.MATERIALIZED_VIEW

    @property
    def is_source(self) -> bool:
        """Check if this is a source type."""
        return self == MaterializeRelationType.SOURCE

    @property
    def is_sink(self) -> bool:
        """Check if this is a sink type."""
        return self == MaterializeRelationType.SINK
