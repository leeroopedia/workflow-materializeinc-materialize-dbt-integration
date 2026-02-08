-- Utility macros for cluster management in Materialize dbt projects.
--
-- These macros help with common cluster operations like checking existence,
-- generating deploy cluster names, and validating cluster assignments.

{% macro cluster_exists(cluster_name) %}
    {% set query %}
        SELECT count(*) > 0
        FROM mz_clusters
        WHERE name = {{ dbt.string_literal(cluster_name) }}
    {% endset %}

    {% set count = run_query(query) %}
    {% if execute %}
        {{ return(count.rows[0][0]) }}
    {% endif %}
{% endmacro %}


{% macro schema_exists(schema_name) %}
    {% set query %}
        SELECT count(*) > 0
        FROM mz_schemas
        JOIN mz_databases ON mz_schemas.database_id = mz_databases.id
        WHERE mz_schemas.name = {{ dbt.string_literal(schema_name) }}
            AND mz_databases.name = current_database()
    {% endset %}

    {% set count = run_query(query) %}
    {% if execute %}
        {{ return(count.rows[0][0]) }}
    {% endif %}
{% endmacro %}


{% macro generate_deploy_cluster_name(custom_cluster_name) %}
    {{ return(custom_cluster_name ~ '_dbt_deploy') }}
{% endmacro %}
