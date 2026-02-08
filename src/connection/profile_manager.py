"""
Profile management for dbt-Materialize connections.

Handles generation and validation of dbt profiles.yml configurations
targeting Materialize instances with proper connection parameters,
SSL settings, and cluster routing.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

logger = logging.getLogger(__name__)

SUPPORTED_MATERIALIZE_VERSIONS = ">=0.68.0"
DEFAULT_PORT = 6875
DEFAULT_DATABASE = "materialize"
DEFAULT_SCHEMA = "public"
DEFAULT_SSLMODE = "require"


@dataclass
class MaterializeConnectionConfig:
    """Connection parameters for a Materialize instance.

    Args:
        host: Hostname of the Materialize instance.
        port: Port number (default 6875).
        user: Database user for authentication.
        password: Password for authentication.
        database: Target database name.
        schema: Default schema.
        cluster: Target cluster name. If None, uses the role's default cluster.
        sslmode: SSL mode for the connection (default 'require').
        keepalives_idle: TCP keepalive idle time in seconds (default 0).
        connect_timeout: Connection timeout in seconds (default 10).
        retries: Number of connection retries (default 1).
        search_path: Optional search path override.
        threads: Number of dbt threads (default 1).

    Example:
        >>> config = MaterializeConnectionConfig(
        ...     host="my-instance.materialize.cloud",
        ...     user="user@example.com",
        ...     password="secret",
        ... )
        >>> profile = ProfileManager.generate_profile("my_project", config)
    """

    host: str
    user: str
    password: str
    port: int = DEFAULT_PORT
    database: str = DEFAULT_DATABASE
    schema: str = DEFAULT_SCHEMA
    cluster: Optional[str] = None
    sslmode: str = DEFAULT_SSLMODE
    keepalives_idle: int = 0
    connect_timeout: int = 10
    retries: int = 1
    search_path: Optional[str] = None
    threads: int = 1

    def to_profile_dict(self) -> Dict[str, Any]:
        """Convert to a dbt profile output configuration dictionary.

        Returns:
            Dictionary suitable for use as a dbt profile output entry.
        """
        profile: Dict[str, Any] = {
            "type": "materialize",
            "threads": self.threads,
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "pass": self.password,
            "dbname": self.database,
            "schema": self.schema,
            "sslmode": self.sslmode,
            "keepalives_idle": self.keepalives_idle,
            "connect_timeout": self.connect_timeout,
            "retries": self.retries,
        }
        if self.cluster:
            profile["cluster"] = self.cluster
        if self.search_path:
            profile["search_path"] = self.search_path
        return profile


@dataclass
class ProfileManager:
    """Manages dbt profile generation and validation for Materialize.

    Generates profiles.yml content with the correct adapter type, connection
    parameters, and Materialize-specific session settings.

    Args:
        project_name: Name of the dbt project.
        targets: Mapping of target names to connection configs.
        default_target: Which target to use by default.

    Example:
        >>> manager = ProfileManager(
        ...     project_name="my_analytics",
        ...     targets={"dev": MaterializeConnectionConfig(...)},
        ... )
        >>> manager.write_profile(Path("~/.dbt/profiles.yml"))
    """

    project_name: str
    targets: Dict[str, MaterializeConnectionConfig] = field(default_factory=dict)
    default_target: str = "dev"

    def add_target(self, name: str, config: MaterializeConnectionConfig) -> None:
        """Add a connection target.

        Args:
            name: Target name (e.g., 'dev', 'prod').
            config: Connection configuration for this target.
        """
        self.targets[name] = config
        logger.info("Added target '%s' for host %s:%d", name, config.host, config.port)

    def generate_profile(self) -> Dict[str, Any]:
        """Generate a complete dbt profile dictionary.

        Returns:
            Dictionary representing the full profiles.yml content.

        Raises:
            ValueError: If no targets are configured.
        """
        if not self.targets:
            raise ValueError("At least one target must be configured")

        if self.default_target not in self.targets:
            raise ValueError(
                f"Default target '{self.default_target}' not found in "
                f"configured targets: {list(self.targets.keys())}"
            )

        outputs = {
            name: config.to_profile_dict() for name, config in self.targets.items()
        }

        return {
            self.project_name: {
                "target": self.default_target,
                "outputs": outputs,
            }
        }

    def write_profile(self, path: Path) -> None:
        """Write the profile to a YAML file.

        Args:
            path: File path to write the profiles.yml content to.
        """
        profile = self.generate_profile()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            yaml.dump(profile, f, default_flow_style=False, sort_keys=False)
        logger.info("Wrote dbt profile to %s", path)

    def validate(self) -> bool:
        """Validate that the profile configuration is well-formed.

        Returns:
            True if configuration is valid.

        Raises:
            ValueError: If configuration has issues.
        """
        if not self.targets:
            raise ValueError("No targets configured")

        for name, config in self.targets.items():
            if not config.host:
                raise ValueError(f"Target '{name}' missing host")
            if not config.user:
                raise ValueError(f"Target '{name}' missing user")
            if config.port < 1 or config.port > 65535:
                raise ValueError(f"Target '{name}' has invalid port: {config.port}")

        logger.info("Profile validation passed for %d target(s)", len(self.targets))
        return True
