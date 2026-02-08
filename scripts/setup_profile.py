#!/usr/bin/env python3
"""
Set up a dbt profile for connecting to Materialize.

Generates a profiles.yml file with the specified connection parameters.
Can create profiles for both local development and cloud instances.

Usage:
    python scripts/setup_profile.py --host localhost --user materialize
    python scripts/setup_profile.py --host my.materialize.cloud --user user@example.com --password secret --sslmode require
    python scripts/setup_profile.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.connection.profile_manager import (
    MaterializeConnectionConfig,
    ProfileManager,
)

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
        "--host",
        required=True,
        help="Materialize host (e.g., localhost or my.materialize.cloud)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=6875,
        help="Materialize port (default: 6875)",
    )
    parser.add_argument(
        "--user",
        required=True,
        help="Database user",
    )
    parser.add_argument(
        "--password",
        default="",
        help="Database password (default: empty for local dev)",
    )
    parser.add_argument(
        "--database",
        default="materialize",
        help="Database name (default: materialize)",
    )
    parser.add_argument(
        "--schema",
        default="public",
        help="Default schema (default: public)",
    )
    parser.add_argument(
        "--cluster",
        default=None,
        help="Default cluster (default: role's default cluster)",
    )
    parser.add_argument(
        "--sslmode",
        default="disable",
        choices=["disable", "require", "verify-ca", "verify-full"],
        help="SSL mode (default: disable for local, use 'require' for cloud)",
    )
    parser.add_argument(
        "--target-name",
        default="dev",
        help="dbt target name (default: dev)",
    )
    parser.add_argument(
        "--project-name",
        default="materialize_dbt_project",
        help="dbt project name (default: materialize_dbt_project)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path.home() / ".dbt" / "profiles.yml",
        help="Output path for profiles.yml (default: ~/.dbt/profiles.yml)",
    )

    args = parser.parse_args()

    config = MaterializeConnectionConfig(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
        schema=args.schema,
        cluster=args.cluster,
        sslmode=args.sslmode,
    )

    manager = ProfileManager(
        project_name=args.project_name,
        default_target=args.target_name,
    )
    manager.add_target(args.target_name, config)
    manager.validate()
    manager.write_profile(args.output)

    logger.info("Profile written to %s", args.output)
    logger.info("Test with: dbt debug --project-dir <your-project-dir>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
