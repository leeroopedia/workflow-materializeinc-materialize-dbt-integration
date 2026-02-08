-- Reference macro: Promote deployment to production.
--
-- This macro atomically swaps deployment schemas/clusters with production
-- using ALTER SCHEMA SWAP and ALTER CLUSTER SWAP within a transaction.
--
-- Usage:
--   dbt run-operation deploy_promote
--   dbt run-operation deploy_promote --args '{dry_run: True}'
--   dbt run-operation deploy_promote --args '{wait: True, poll_interval: 15, lag_threshold: "1s"}'
--
-- Parameters:
--   wait (bool): Wait for deployment to be fully hydrated before swap.
--   poll_interval (int): Seconds between replication lag checks.
--   lag_threshold (str): Maximum acceptable lag (e.g., '1s', '5s').
--   dry_run (bool): Log swap commands without executing.
--
-- Note: This is a reference copy. The actual implementation is provided
-- by the dbt-materialize adapter package.

{% macro deploy_promote_reference(wait=False, poll_interval=15, lag_threshold='1s', dry_run=False) %}
    {{ log("deploy_promote: Atomically swaps deployment and production", info=True) }}
    {{ log("deploy_promote: Uses ALTER SCHEMA SWAP and ALTER CLUSTER SWAP", info=True) }}
{% endmacro %}
