-- Reference macro: Materialize materialized view creation.
--
-- The dbt-materialize adapter creates materialized views using the
-- standard CREATE MATERIALIZED VIEW syntax, with support for:
-- - Cluster assignment (IN CLUSTER <name>)
-- - ASSERT NOT NULL constraints
-- - Refresh interval configuration
-- - Index creation
--
-- In your dbt models:
--
--   {{ config(
--       materialized='materialized_view',
--       cluster='analytics',
--       indexes=[{'columns': ['user_id']}]
--   ) }}
--   SELECT user_id, count(*) as event_count
--   FROM {{ ref('stg_events') }}
--   GROUP BY user_id

{% macro materialize__create_materialized_view_as(relation, sql) %}
    {%- set cluster = config.get('cluster', target.cluster) -%}
    {%- set refresh_interval = adapter.parse_refresh_interval(config.get('refresh_interval')) -%}
    {%- set not_null_columns = adapter.render_raw_columns_constraints(config.get('raw_columns', {})) -%}

    CREATE MATERIALIZED VIEW {{ relation }}
    {% if cluster %}IN CLUSTER {{ adapter.quote(cluster) }}{% endif %}
    {% if not_null_columns | length > 0 %}
    WITH (
        {% for col in not_null_columns %}ASSERT {{ col }}{% if not loop.last %}, {% endif %}{% endfor %}
    )
    {% endif %}
    AS (
        {{ sql }}
    )
    {% if refresh_interval %}
        {% if refresh_interval.every %}
        WITH (REFRESH EVERY '{{ refresh_interval.every }}'
            {% if refresh_interval.aligned_to %} ALIGNED TO '{{ refresh_interval.aligned_to }}'{% endif %}
        )
        {% elif refresh_interval.at %}
        WITH (REFRESH AT '{{ refresh_interval.at }}')
        {% elif refresh_interval.at_creation %}
        WITH (REFRESH AT CREATION)
        {% endif %}
    {% endif %}
{% endmacro %}
