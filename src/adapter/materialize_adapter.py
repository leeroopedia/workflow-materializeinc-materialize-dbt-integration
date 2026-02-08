"""
Materialize adapter configuration and utilities.

Provides configuration dataclasses and helper functions for working with
the dbt-materialize adapter, including index definitions, refresh intervals,
cluster assignments, and model materializations.
"""

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class MaterializationType(str, Enum):
    """Supported dbt materializations for Materialize.

    Materialize supports a specific set of materializations that map to
    its native object types. Note that `table` creates a materialized view
    (true table support is pending), and `incremental` is not supported
    because materialized views handle incremental computation natively.
    """

    SOURCE = "source"
    SOURCE_TABLE = "source_table"
    VIEW = "view"
    MATERIALIZED_VIEW = "materialized_view"
    TABLE = "table"
    SINK = "sink"
    EPHEMERAL = "ephemeral"


@dataclass
class IndexConfig:
    """Configuration for a Materialize index on a relation.

    Args:
        columns: Columns to include in the index. If None and default is True,
            all columns are used.
        default: If True, create an index using all columns.
        name: Custom name for the index. Auto-generated if not specified.
        cluster: Cluster to create the index in. Defaults to the relation's cluster.

    Example:
        >>> idx = IndexConfig(columns=["user_id", "created_at"])
        >>> idx.to_config_dict()
        {'columns': ['user_id', 'created_at'], 'default': False}
    """

    columns: Optional[List[str]] = None
    default: bool = False
    name: Optional[str] = None
    cluster: Optional[str] = None

    def to_config_dict(self) -> Dict[str, Any]:
        """Convert to a dbt model config dictionary entry."""
        config: Dict[str, Any] = {}
        if self.columns:
            config["columns"] = self.columns
        if self.default:
            config["default"] = True
        if self.name:
            config["name"] = self.name
        if self.cluster:
            config["cluster"] = self.cluster
        return config


@dataclass
class RefreshIntervalConfig:
    """Configuration for materialized view refresh scheduling.

    Materialize supports several refresh strategies for materialized views:
    - ON COMMIT (default): Refresh whenever upstream data changes.
    - EVERY <interval>: Refresh at a regular interval.
    - AT <timestamp>: Refresh at a specific time.
    - AT CREATION: Refresh once when created.

    Args:
        at: Specific timestamp to refresh at (e.g., 'TIMESTAMPTZ 2024-01-01').
        at_creation: If True, refresh only at creation time.
        every: Refresh interval (e.g., '1 hour', '30 minutes').
        aligned_to: Alignment timestamp for periodic refreshes.
        on_commit: If True, refresh on every commit (default behavior).

    Example:
        >>> refresh = RefreshIntervalConfig(every="1 hour")
        >>> refresh.to_config_dict()
        {'every': '1 hour'}
    """

    at: Optional[str] = None
    at_creation: bool = False
    every: Optional[str] = None
    aligned_to: Optional[str] = None
    on_commit: bool = False

    def to_config_dict(self) -> Dict[str, Any]:
        """Convert to a dbt model config dictionary entry."""
        config: Dict[str, Any] = {}
        if self.at:
            config["at"] = self.at
        if self.at_creation:
            config["at_creation"] = True
        if self.every:
            config["every"] = self.every
        if self.aligned_to:
            config["aligned_to"] = self.aligned_to
        if self.on_commit:
            config["on_commit"] = True
        return config


@dataclass
class MaterializeAdapterConfig:
    """Full configuration for a Materialize dbt model.

    Combines materialization type, cluster assignment, index definitions,
    and refresh interval into a single configuration object that can be
    applied to a dbt model.

    Args:
        materialization: The dbt materialization type to use.
        cluster: Target cluster for this model.
        indexes: List of index configurations.
        refresh_interval: Refresh interval for materialized views.
        schema: Target schema for this model.
        retain_history: History retention setting.

    Example:
        >>> config = MaterializeAdapterConfig(
        ...     materialization=MaterializationType.MATERIALIZED_VIEW,
        ...     cluster="analytics",
        ...     indexes=[IndexConfig(columns=["user_id"])],
        ... )
        >>> config.to_model_config()
    """

    materialization: MaterializationType = MaterializationType.MATERIALIZED_VIEW
    cluster: Optional[str] = None
    indexes: List[IndexConfig] = field(default_factory=list)
    refresh_interval: Optional[RefreshIntervalConfig] = None
    schema: Optional[str] = None
    retain_history: Optional[str] = None

    def to_model_config(self) -> Dict[str, Any]:
        """Generate a dbt model config dictionary.

        Returns:
            Dictionary suitable for use in dbt_project.yml model config.
        """
        config: Dict[str, Any] = {
            "materialized": self.materialization.value,
        }
        if self.cluster:
            config["cluster"] = self.cluster
        if self.schema:
            config["schema"] = self.schema
        if self.indexes:
            config["indexes"] = [idx.to_config_dict() for idx in self.indexes]
        if self.refresh_interval:
            config["refresh_interval"] = self.refresh_interval.to_config_dict()
        if self.retain_history:
            config["retain_history"] = self.retain_history
        return config

    def validate(self) -> bool:
        """Validate the configuration for internal consistency.

        Returns:
            True if valid.

        Raises:
            ValueError: If configuration is inconsistent.
        """
        if self.refresh_interval and self.materialization != MaterializationType.MATERIALIZED_VIEW:
            raise ValueError(
                "refresh_interval is only supported for materialized_view materialization"
            )

        if self.materialization == MaterializationType.SOURCE and self.indexes:
            logger.warning(
                "Indexes on sources should typically be placed on source_tables instead"
            )

        return True
