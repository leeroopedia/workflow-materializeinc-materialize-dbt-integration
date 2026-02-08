"""Tests for the ProfileManager and connection configuration."""

import sys
import tempfile
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.connection.profile_manager import (
    MaterializeConnectionConfig,
    ProfileManager,
)


class TestMaterializeConnectionConfig:
    def test_defaults(self):
        config = MaterializeConnectionConfig(
            host="localhost",
            user="materialize",
            password="",
        )
        assert config.port == 6875
        assert config.database == "materialize"
        assert config.schema == "public"
        assert config.sslmode == "require"
        assert config.cluster is None

    def test_to_profile_dict_minimal(self):
        config = MaterializeConnectionConfig(
            host="localhost",
            user="materialize",
            password="",
        )
        profile = config.to_profile_dict()
        assert profile["type"] == "materialize"
        assert profile["host"] == "localhost"
        assert profile["port"] == 6875
        assert profile["user"] == "materialize"
        assert "cluster" not in profile

    def test_to_profile_dict_with_cluster(self):
        config = MaterializeConnectionConfig(
            host="cloud.materialize.com",
            user="user@example.com",
            password="secret",
            cluster="analytics",
        )
        profile = config.to_profile_dict()
        assert profile["cluster"] == "analytics"
        assert profile["pass"] == "secret"


class TestProfileManager:
    def test_generate_profile(self):
        manager = ProfileManager(
            project_name="test_project",
            default_target="dev",
        )
        manager.add_target(
            "dev",
            MaterializeConnectionConfig(
                host="localhost",
                user="materialize",
                password="",
            ),
        )
        profile = manager.generate_profile()
        assert "test_project" in profile
        assert profile["test_project"]["target"] == "dev"
        assert "dev" in profile["test_project"]["outputs"]

    def test_generate_profile_no_targets_raises(self):
        manager = ProfileManager(project_name="test_project")
        with pytest.raises(ValueError, match="at least one target"):
            manager.generate_profile()

    def test_generate_profile_invalid_default_raises(self):
        manager = ProfileManager(
            project_name="test_project",
            default_target="missing",
        )
        manager.add_target(
            "dev",
            MaterializeConnectionConfig(
                host="localhost", user="materialize", password=""
            ),
        )
        with pytest.raises(ValueError, match="not found"):
            manager.generate_profile()

    def test_write_profile(self):
        manager = ProfileManager(
            project_name="test_project",
            default_target="dev",
        )
        manager.add_target(
            "dev",
            MaterializeConnectionConfig(
                host="localhost", user="materialize", password=""
            ),
        )

        with tempfile.NamedTemporaryFile(suffix=".yml", delete=False) as f:
            path = Path(f.name)

        manager.write_profile(path)

        with open(path) as f:
            content = yaml.safe_load(f)

        assert "test_project" in content
        assert content["test_project"]["outputs"]["dev"]["type"] == "materialize"

        path.unlink()

    def test_validate_missing_host(self):
        manager = ProfileManager(project_name="test")
        manager.add_target(
            "dev",
            MaterializeConnectionConfig(host="", user="materialize", password=""),
        )
        with pytest.raises(ValueError, match="missing host"):
            manager.validate()

    def test_validate_invalid_port(self):
        manager = ProfileManager(project_name="test")
        manager.add_target(
            "dev",
            MaterializeConnectionConfig(
                host="localhost", user="materialize", password="", port=0
            ),
        )
        with pytest.raises(ValueError, match="invalid port"):
            manager.validate()
