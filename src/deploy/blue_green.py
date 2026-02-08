"""
Blue-green deployment utilities for Materialize dbt projects.

Implements the deployment workflow that uses schema and cluster swaps
to achieve zero-downtime deployments. The process creates staging
environments (suffixed with _dbt_deploy), builds objects there, waits
for replication to catch up, and then atomically swaps staging with
production using ALTER SCHEMA SWAP and ALTER CLUSTER SWAP.
"""

import logging
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


@dataclass
class DeploymentTarget:
    """Configuration for a single deployment target.

    Args:
        schemas: Production schemas to deploy.
        clusters: Production clusters to deploy.

    Example:
        >>> target = DeploymentTarget(
        ...     schemas=["public", "analytics"],
        ...     clusters=["default", "analytics_cluster"],
        ... )
    """

    schemas: List[str] = field(default_factory=list)
    clusters: List[str] = field(default_factory=list)


@dataclass
class BlueGreenDeployer:
    """Orchestrates blue-green deployments for Materialize dbt projects.

    The blue-green deployment pattern works as follows:
    1. **Init**: Create shadow schemas/clusters suffixed with _dbt_deploy.
    2. **Build**: Run dbt with --vars 'deploy: True' to build into staging.
    3. **Await**: Wait for all materialized views to be fully hydrated.
    4. **Promote**: Atomically swap staging and production via ALTER SWAP.
    5. **Cleanup**: Drop the old production (now in staging slot).

    Args:
        project_dir: Path to the dbt project directory.
        targets: Mapping of target names to deployment configurations.
        profile_target: The dbt profile target to use.
        poll_interval: Seconds between replication lag checks during await.
        lag_threshold: Maximum acceptable replication lag (e.g., '1s').

    Example:
        >>> deployer = BlueGreenDeployer(
        ...     project_dir=Path("./my_dbt_project"),
        ...     targets={"prod": DeploymentTarget(
        ...         schemas=["public"],
        ...         clusters=["default"],
        ...     )},
        ... )
        >>> deployer.run_full_deployment()
    """

    project_dir: Path
    targets: Dict[str, DeploymentTarget] = field(default_factory=dict)
    profile_target: str = "prod"
    poll_interval: int = 15
    lag_threshold: str = "1s"

    def _run_dbt(self, *args: str) -> subprocess.CompletedProcess:
        """Execute a dbt command.

        Args:
            *args: Arguments to pass to dbt.

        Returns:
            Completed process result.

        Raises:
            subprocess.CalledProcessError: If the dbt command fails.
        """
        cmd = ["dbt", *args, "--project-dir", str(self.project_dir)]
        logger.info("Running: %s", " ".join(cmd))
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        if result.stdout:
            logger.debug("stdout: %s", result.stdout)
        return result

    def init_deployment(self, ignore_existing_objects: bool = False) -> None:
        """Initialize the deployment environment.

        Creates shadow schemas and clusters with _dbt_deploy suffix,
        copying grants and default privileges from production.

        Args:
            ignore_existing_objects: If True, skip errors about non-empty
                deployment schemas.
        """
        logger.info("Initializing deployment environment")
        args = [
            "run-operation",
            "deploy_init",
        ]
        if ignore_existing_objects:
            args.extend(["--args", "{ignore_existing_objects: True}"])
        self._run_dbt(*args)
        logger.info("Deployment environment initialized")

    def build(self, select: Optional[str] = None, exclude: Optional[str] = None) -> None:
        """Build dbt models in the deployment environment.

        Runs dbt with deploy mode enabled, which routes objects to the
        _dbt_deploy shadow schemas and clusters.

        Args:
            select: Optional dbt model selection string.
            exclude: Optional dbt model exclusion string.
        """
        logger.info("Building models in deployment environment")
        args = ["run", "--vars", "deploy: True", "--target", self.profile_target]
        if select:
            args.extend(["--select", select])
        if exclude:
            args.extend(["--exclude", exclude])
        self._run_dbt(*args)
        logger.info("Models built successfully in deployment environment")

    def run_tests(self, select: Optional[str] = None) -> None:
        """Run dbt tests against the deployment environment.

        Args:
            select: Optional dbt test selection string.
        """
        logger.info("Running tests in deployment environment")
        args = ["test", "--vars", "deploy: True", "--target", self.profile_target]
        if select:
            args.extend(["--select", select])
        self._run_dbt(*args)
        logger.info("All tests passed")

    def await_hydration(self) -> None:
        """Wait for materialized views in deployment to be fully hydrated.

        Polls replication lag at the configured interval until all objects
        are within the lag threshold.
        """
        logger.info(
            "Waiting for deployment hydration (threshold=%s, interval=%ds)",
            self.lag_threshold,
            self.poll_interval,
        )
        args = [
            "run-operation",
            "deploy_await",
            "--args",
            f"{{poll_interval: {self.poll_interval}, lag_threshold: '{self.lag_threshold}'}}",
        ]
        self._run_dbt(*args)
        logger.info("Deployment is fully hydrated")

    def promote(self, dry_run: bool = False, wait: bool = False) -> None:
        """Promote the deployment to production.

        Atomically swaps the deployment schemas/clusters with production
        using ALTER SCHEMA SWAP and ALTER CLUSTER SWAP within a transaction.

        Args:
            dry_run: If True, log the swap commands without executing them.
            wait: If True, wait for hydration before promoting.
        """
        mode = "DRY RUN" if dry_run else "LIVE"
        logger.info("Promoting deployment (%s)", mode)
        args_dict: Dict[str, Any] = {"dry_run": dry_run}
        if wait:
            args_dict["wait"] = True
            args_dict["poll_interval"] = self.poll_interval
            args_dict["lag_threshold"] = self.lag_threshold

        args = [
            "run-operation",
            "deploy_promote",
            "--args",
            str(args_dict),
        ]
        self._run_dbt(*args)
        logger.info("Deployment promoted to production")

    def cleanup(self) -> None:
        """Clean up deployment artifacts.

        Drops the _dbt_deploy schemas and clusters that now contain
        the previous production objects.
        """
        logger.info("Cleaning up deployment artifacts")
        self._run_dbt("run-operation", "deploy_cleanup")
        logger.info("Deployment artifacts cleaned up")

    def run_full_deployment(
        self,
        dry_run: bool = False,
        skip_tests: bool = False,
        select: Optional[str] = None,
    ) -> None:
        """Execute the full blue-green deployment workflow.

        Steps:
        1. Initialize deployment environment (create shadow objects).
        2. Build dbt models in deployment environment.
        3. Optionally run tests.
        4. Wait for materialized views to hydrate.
        5. Promote (swap) deployment to production.
        6. Clean up old deployment artifacts.

        Args:
            dry_run: If True, perform a dry run of the promotion step.
            skip_tests: If True, skip the test step.
            select: Optional dbt model selection string.
        """
        logger.info("Starting full blue-green deployment")

        self.init_deployment()
        self.build(select=select)

        if not skip_tests:
            self.run_tests()

        self.await_hydration()
        self.promote(dry_run=dry_run)

        if not dry_run:
            self.cleanup()

        logger.info("Blue-green deployment completed successfully")

    def generate_deployment_config(self) -> Dict[str, Any]:
        """Generate the deployment variable for dbt_project.yml.

        Returns:
            Dictionary to be set as the 'deployment' var in dbt_project.yml.

        Example:
            >>> config = deployer.generate_deployment_config()
            >>> # Add to dbt_project.yml vars section:
            >>> # vars:
            >>> #   deployment:
            >>> #     prod:
            >>> #       schemas: [public, analytics]
            >>> #       clusters: [default]
        """
        return {
            name: {
                "schemas": target.schemas,
                "clusters": target.clusters,
            }
            for name, target in self.targets.items()
        }
