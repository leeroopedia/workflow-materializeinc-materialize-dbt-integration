# dbt-Materialize Integration Workflow

> Define, deploy, and manage real-time data transformations in Materialize using the dbt framework.

## Overview

### What is this?

This repository implements the workflow for integrating [dbt](https://www.getdbt.com/) (data build tool) with [Materialize](https://materialize.com/), a streaming database that maintains the results of SQL queries incrementally. It provides the configuration patterns, model examples, deployment utilities, and reference macros needed to run a dbt project against Materialize.

### Why use this?

Materialize can maintain the results of complex SQL queries in real time as new data arrives, but setting up a dbt project to work with its unique features (sources, sinks, materialized views with incremental maintenance, cluster-based compute isolation, blue-green deployments) requires Materialize-specific configuration that differs from traditional data warehouses. This workflow provides a ready-to-use project structure with working examples.

### When to use this?

Use this workflow when:
- Your team uses dbt for data transformation and wants to target Materialize.
- You need version-controlled, dependency-aware SQL transformations with Materialize's real-time incremental computation.
- You want to set up blue-green (zero-downtime) deployments for Materialize dbt projects.

**Example use cases:**
- Building real-time analytics dashboards powered by incrementally maintained materialized views.
- Defining streaming data pipelines that ingest from Kafka and serve results via Materialize views.
- Deploying dbt model changes to production Materialize with zero downtime using schema/cluster swaps.

---

## Quick Start

### Prerequisites

- Python 3.10+
- A running Materialize instance (local or [Materialize Cloud](https://materialize.com/cloud/))
- `pip` for installing dependencies

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-materializeinc-materialize-dbt-integration.git
cd workflow-materializeinc-materialize-dbt-integration
pip install -r requirements.txt
```

### Basic Usage

**1. Set up a dbt profile:**

```bash
# For local development
python scripts/setup_profile.py --host localhost --user materialize --sslmode disable

# For Materialize Cloud
python scripts/setup_profile.py \
    --host <your-region>.aws.materialize.cloud \
    --user user@example.com \
    --password <your-app-password> \
    --sslmode require \
    --target-name prod
```

**2. Run dbt models:**

```bash
python scripts/run_dbt.py run
python scripts/run_dbt.py test
```

---

## Project Structure

```
workflow-materializeinc-materialize-dbt-integration/
├── README.md
├── requirements.txt
├── .gitignore
├── config/                          # dbt project configuration
│   ├── dbt_project.yml             # dbt project settings and model configs
│   └── profiles.yml                # Connection profiles (template)
├── src/                            # Python utilities
│   ├── adapter/                    # Adapter config helpers
│   │   └── materialize_adapter.py  # Materialization types, index/refresh config
│   ├── connection/                 # Connection management
│   │   └── profile_manager.py     # Profile generation and validation
│   ├── deploy/                     # Deployment orchestration
│   │   └── blue_green.py          # Blue-green deployment workflow
│   └── relation/                   # Relation type definitions
│       └── relation_types.py      # Source, Sink, MaterializedView types
├── models/                         # Example dbt models
│   ├── staging/                    # Staging views (lightweight transforms)
│   │   ├── sources.yml            # Source definitions
│   │   └── stg_pageviews.sql      # Example staging model
│   └── marts/                      # Mart materialized views (aggregations)
│       ├── schema.yml             # Model documentation and tests
│       └── pageview_counts.sql    # Example mart model
├── macros/                         # SQL macros
│   ├── materializations/          # Materialization reference macros
│   │   ├── create_source.sql      # Source creation pattern
│   │   └── create_materialized_view.sql  # Materialized view pattern
│   ├── deploy/                     # Blue-green deployment macros
│   │   ├── deploy_init.sql        # Initialize deployment environment
│   │   └── deploy_promote.sql     # Promote deployment to production
│   └── utils/                      # Utility macros
│       └── cluster_helpers.sql    # Cluster/schema existence checks
├── scripts/                        # Entry point scripts
│   ├── setup_profile.py           # Generate dbt profiles.yml
│   ├── run_dbt.py                 # Run dbt commands
│   └── deploy.py                  # Orchestrate blue-green deployment
└── tests/                          # Unit tests
    ├── test_profile_manager.py    # Connection config tests
    ├── test_adapter_config.py     # Adapter config tests
    └── test_relation_types.py     # Relation type tests
```

**Why this structure?** dbt projects follow a convention-over-configuration pattern with specific directories for models, macros, and tests. This repository adds `src/` for Python utilities that handle tasks dbt alone cannot (profile generation, deployment orchestration) and `scripts/` for clear entry points. The `config/` directory holds the dbt project definition separately from the Python package code.

---

## Configuration

### dbt Profile (profiles.yml)

The profile defines how dbt connects to your Materialize instance:

```yaml
materialize_dbt_project:
  target: dev
  outputs:
    dev:
      type: materialize
      host: localhost
      port: 6875
      user: materialize
      pass: ""
      dbname: materialize
      schema: public
      cluster: quickstart
      sslmode: disable
```

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `type` | Must be `materialize` | `materialize` |
| `host` | Materialize hostname | - |
| `port` | Materialize port | `6875` |
| `user` | Database user | - |
| `cluster` | Target compute cluster | Role's default |
| `sslmode` | SSL mode (`disable`, `require`) | `require` |
| `threads` | Parallel dbt threads | `1` |

### Model Configuration

Models support Materialize-specific options:

```yaml
# In dbt_project.yml or model config blocks
models:
  my_project:
    marts:
      +materialized: materialized_view
      +cluster: analytics
```

| Option | Description | Applies To |
|--------|-------------|------------|
| `materialized` | Object type: `view`, `materialized_view`, `source`, `sink`, `table` | All models |
| `cluster` | Compute cluster for this model | All models |
| `indexes` | Index definitions (columns, name, cluster) | Views, materialized views, sources |
| `refresh_interval` | Refresh schedule (`every`, `at`, `on_commit`) | Materialized views |

---

## Detailed Usage

### Step 1: Configure dbt Profile

Set up connection parameters for your Materialize instance. The adapter uses psycopg2 with Materialize-specific session settings (catalog query routing, welcome message suppression).

```bash
python scripts/setup_profile.py --host localhost --user materialize
```

### Step 2: Define Sources and Models

Create dbt source definitions for external data streams and SQL models:

- **Sources** (`materialized='source'`): Ingest from Kafka, PostgreSQL, or MySQL.
- **Views** (`materialized='view'`): On-demand SQL transformations.
- **Materialized views** (`materialized='materialized_view'`): Incrementally maintained results.
- **Sinks** (`materialized='sink'`): Push results to Kafka topics.

Note: The `table` materialization creates a materialized view. `incremental` and `snapshot` are not supported -- use materialized views instead.

### Step 3: Configure Clusters and Indexes

Assign models to clusters for compute isolation and define indexes:

```sql
-- In a model file
{{ config(
    materialized='materialized_view',
    cluster='analytics',
    indexes=[{'columns': ['user_id'], 'name': 'idx_user_id'}]
) }}
```

### Step 4: Execute dbt Commands

```bash
python scripts/run_dbt.py run           # Deploy all models
python scripts/run_dbt.py test          # Run data quality tests
python scripts/run_dbt.py run --select staging  # Deploy only staging models
```

### Step 5: Blue-Green Deployment

For zero-downtime production deployments:

```bash
# Full deployment workflow
python scripts/deploy.py --schemas public --clusters production

# Dry run (shows swap commands without executing)
python scripts/deploy.py --schemas public --clusters production --dry-run

# Skip tests for faster iteration
python scripts/deploy.py --schemas public --clusters production --skip-tests
```

The blue-green deployment:
1. Creates `_dbt_deploy` shadow schemas and clusters.
2. Builds models in the shadow environment.
3. Waits for materialized views to fully hydrate.
4. Atomically swaps shadow and production via `ALTER SCHEMA SWAP` / `ALTER CLUSTER SWAP`.
5. Cleans up old deployment artifacts.

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/
```

### Code Style

This project uses standard Python conventions with type hints. Format with:

```bash
pip install black
black src/ scripts/ tests/
```

---

## References

- [Materialize documentation](https://materialize.com/docs/)
- [dbt-materialize adapter](https://github.com/MaterializeInc/materialize/tree/main/misc/dbt-materialize)
- [dbt documentation](https://docs.getdbt.com/)
- [dbt-materialize on PyPI](https://pypi.org/project/dbt-materialize/)
- [Materialize dbt guide](https://materialize.com/docs/guides/dbt/)
- [Source repository: MaterializeInc/materialize](https://github.com/MaterializeInc/materialize)

---

## License

Apache License 2.0. See the [Materialize repository](https://github.com/MaterializeInc/materialize) for the original adapter source.
