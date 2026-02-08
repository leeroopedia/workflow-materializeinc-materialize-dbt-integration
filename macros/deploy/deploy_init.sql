-- Reference macro: Initialize blue-green deployment environment.
--
-- This macro is provided by the dbt-materialize adapter and creates
-- shadow schemas and clusters with _dbt_deploy suffix. It:
-- 1. Validates that production schemas and clusters exist.
-- 2. Creates deployment schemas (e.g., public_dbt_deploy).
-- 3. Creates deployment clusters matching production cluster configs.
-- 4. Copies grants and default privileges from production to deployment.
--
-- Usage:
--   dbt run-operation deploy_init
--   dbt run-operation deploy_init --args '{ignore_existing_objects: True}'
--
-- Note: This is a reference copy. The actual implementation is provided
-- by the dbt-materialize adapter package.

{% macro deploy_init_reference(ignore_existing_objects=False) %}
    {{ log("deploy_init: Creates _dbt_deploy shadow schemas/clusters", info=True) }}
    {{ log("deploy_init: Copies grants from production to deployment", info=True) }}
    {{ log("deploy_init: Use the dbt-materialize adapter's built-in macro", info=True) }}
{% endmacro %}
