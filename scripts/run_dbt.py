#!/usr/bin/env python3
"""
Execute dbt commands against a Materialize instance.

Wraps common dbt commands with Materialize-specific defaults and
provides a streamlined interface for the dbt workflow.

Usage:
    python scripts/run_dbt.py run
    python scripts/run_dbt.py test
    python scripts/run_dbt.py run --select staging
    python scripts/run_dbt.py docs generate
    python scripts/run_dbt.py --help
"""

import argparse
import logging
import subprocess
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

PROJECT_DIR = Path(__file__).resolve().parent.parent


def run_dbt_command(command: str, extra_args: list[str], target: str = "dev") -> int:
    """Execute a dbt command with project defaults.

    Args:
        command: The dbt command to run (e.g., 'run', 'test', 'docs').
        extra_args: Additional arguments to pass to dbt.
        target: The dbt target profile to use.

    Returns:
        Exit code from the dbt process.
    """
    config_dir = PROJECT_DIR / "config"
    profiles_dir = config_dir

    cmd = [
        "dbt",
        command,
        "--project-dir",
        str(PROJECT_DIR / "config"),
        "--profiles-dir",
        str(profiles_dir),
        "--target",
        target,
        *extra_args,
    ]

    logger.info("Running: %s", " ".join(cmd))

    try:
        result = subprocess.run(cmd, check=False)
        if result.returncode == 0:
            logger.info("dbt %s completed successfully", command)
        else:
            logger.error("dbt %s failed with exit code %d", command, result.returncode)
        return result.returncode
    except FileNotFoundError:
        logger.error(
            "dbt command not found. Install with: pip install dbt-core dbt-materialize"
        )
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "command",
        choices=["run", "test", "seed", "docs", "debug", "compile", "clean"],
        help="dbt command to execute",
    )
    parser.add_argument(
        "--target",
        default="dev",
        help="dbt target profile (default: dev)",
    )
    parser.add_argument(
        "--select",
        default=None,
        help="dbt model selection string",
    )
    parser.add_argument(
        "--exclude",
        default=None,
        help="dbt model exclusion string",
    )
    parser.add_argument(
        "--full-refresh",
        action="store_true",
        help="Force full refresh of all models",
    )
    parser.add_argument(
        "extra",
        nargs="*",
        help="Additional arguments passed to dbt",
    )

    args = parser.parse_args()

    extra_args = list(args.extra)
    if args.select:
        extra_args.extend(["--select", args.select])
    if args.exclude:
        extra_args.extend(["--exclude", args.exclude])
    if args.full_refresh:
        extra_args.append("--full-refresh")

    return run_dbt_command(args.command, extra_args, target=args.target)


if __name__ == "__main__":
    sys.exit(main())
