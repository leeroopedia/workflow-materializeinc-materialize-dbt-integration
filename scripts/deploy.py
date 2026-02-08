#!/usr/bin/env python3
"""
Execute a blue-green deployment for a Materialize dbt project.

Orchestrates the full deployment lifecycle:
1. Initialize deployment environment (shadow schemas/clusters)
2. Build dbt models in the deployment environment
3. Run tests against the deployment
4. Wait for materialized views to hydrate
5. Atomically promote deployment to production
6. Clean up old deployment artifacts

Usage:
    python scripts/deploy.py --project-dir ./config
    python scripts/deploy.py --project-dir ./config --dry-run
    python scripts/deploy.py --project-dir ./config --skip-tests
    python scripts/deploy.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.deploy.blue_green import BlueGreenDeployer, DeploymentTarget

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "config",
        help="Path to dbt project directory",
    )
    parser.add_argument(
        "--target",
        default="prod",
        help="dbt profile target for deployment (default: prod)",
    )
    parser.add_argument(
        "--schemas",
        nargs="+",
        default=["public"],
        help="Production schemas to deploy (default: public)",
    )
    parser.add_argument(
        "--clusters",
        nargs="+",
        default=["production"],
        help="Production clusters to deploy (default: production)",
    )
    parser.add_argument(
        "--poll-interval",
        type=int,
        default=15,
        help="Seconds between hydration checks (default: 15)",
    )
    parser.add_argument(
        "--lag-threshold",
        default="1s",
        help="Max acceptable replication lag (default: 1s)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Perform a dry run (log swap commands without executing)",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip running dbt tests",
    )
    parser.add_argument(
        "--select",
        default=None,
        help="dbt model selection string",
    )

    args = parser.parse_args()

    target = DeploymentTarget(
        schemas=args.schemas,
        clusters=args.clusters,
    )

    deployer = BlueGreenDeployer(
        project_dir=args.project_dir,
        targets={args.target: target},
        profile_target=args.target,
        poll_interval=args.poll_interval,
        lag_threshold=args.lag_threshold,
    )

    try:
        deployer.run_full_deployment(
            dry_run=args.dry_run,
            skip_tests=args.skip_tests,
            select=args.select,
        )
        return 0
    except Exception:
        logger.exception("Deployment failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
