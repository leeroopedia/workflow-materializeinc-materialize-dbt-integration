"""Tests for the MaterializeAdapterConfig and related classes."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.adapter.materialize_adapter import (
    IndexConfig,
    MaterializeAdapterConfig,
    MaterializationType,
    RefreshIntervalConfig,
)


class TestIndexConfig:
    def test_basic_index(self):
        idx = IndexConfig(columns=["user_id", "created_at"])
        config = idx.to_config_dict()
        assert config["columns"] == ["user_id", "created_at"]
        assert "default" not in config

    def test_default_index(self):
        idx = IndexConfig(default=True)
        config = idx.to_config_dict()
        assert config["default"] is True
        assert "columns" not in config

    def test_named_index_with_cluster(self):
        idx = IndexConfig(
            columns=["id"],
            name="idx_my_model_id",
            cluster="analytics",
        )
        config = idx.to_config_dict()
        assert config["name"] == "idx_my_model_id"
        assert config["cluster"] == "analytics"


class TestRefreshIntervalConfig:
    def test_every_interval(self):
        refresh = RefreshIntervalConfig(every="1 hour")
        config = refresh.to_config_dict()
        assert config["every"] == "1 hour"

    def test_at_creation(self):
        refresh = RefreshIntervalConfig(at_creation=True)
        config = refresh.to_config_dict()
        assert config["at_creation"] is True

    def test_on_commit(self):
        refresh = RefreshIntervalConfig(on_commit=True)
        config = refresh.to_config_dict()
        assert config["on_commit"] is True


class TestMaterializeAdapterConfig:
    def test_default_config(self):
        config = MaterializeAdapterConfig()
        model_config = config.to_model_config()
        assert model_config["materialized"] == "materialized_view"

    def test_full_config(self):
        config = MaterializeAdapterConfig(
            materialization=MaterializationType.MATERIALIZED_VIEW,
            cluster="analytics",
            schema="marts",
            indexes=[IndexConfig(columns=["user_id"])],
            refresh_interval=RefreshIntervalConfig(every="30 minutes"),
        )
        model_config = config.to_model_config()
        assert model_config["materialized"] == "materialized_view"
        assert model_config["cluster"] == "analytics"
        assert model_config["schema"] == "marts"
        assert len(model_config["indexes"]) == 1
        assert model_config["refresh_interval"]["every"] == "30 minutes"

    def test_view_config(self):
        config = MaterializeAdapterConfig(
            materialization=MaterializationType.VIEW,
            cluster="quickstart",
        )
        model_config = config.to_model_config()
        assert model_config["materialized"] == "view"

    def test_validate_refresh_on_non_mv_raises(self):
        config = MaterializeAdapterConfig(
            materialization=MaterializationType.VIEW,
            refresh_interval=RefreshIntervalConfig(every="1 hour"),
        )
        with pytest.raises(ValueError, match="refresh_interval"):
            config.validate()

    def test_validate_valid_config(self):
        config = MaterializeAdapterConfig(
            materialization=MaterializationType.MATERIALIZED_VIEW,
            cluster="analytics",
        )
        assert config.validate() is True
