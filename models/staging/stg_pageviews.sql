-- Staging model: transform raw pageview events into a clean format.
--
-- This view reads from the upstream pageviews source and applies
-- basic type casting and renaming for downstream consumption.

{{ config(
    materialized='view',
    cluster=var('cluster', 'quickstart')
) }}

SELECT
    id AS pageview_id,
    user_id,
    url,
    timestamp AS viewed_at,
    referrer,
    user_agent
FROM {{ source('raw', 'pageviews') }}
