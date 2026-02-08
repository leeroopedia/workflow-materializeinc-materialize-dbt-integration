-- Reference macro: Materialize source creation.
--
-- The dbt-materialize adapter provides a custom `source` materialization
-- that translates dbt model SQL into CREATE SOURCE statements. This file
-- documents the pattern for reference.
--
-- In your dbt models, define a source using:
--
--   {{ config(materialized='source') }}
--   CREATE SOURCE {{ this }}
--   FROM KAFKA CONNECTION kafka_conn (TOPIC 'events')
--   FORMAT AVRO USING CONFLUENT SCHEMA REGISTRY CONNECTION csr_conn
--   ENVELOPE UPSERT
--
-- The adapter handles idempotent creation (drop + recreate if exists).

{% macro materialize__create_source(relation, sql) %}
    {{ sql }}
{% endmacro %}
