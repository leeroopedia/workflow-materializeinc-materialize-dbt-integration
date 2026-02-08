-- Mart model: real-time pageview counts per URL.
--
-- This materialized view is incrementally maintained by Materialize,
-- automatically updating as new pageview events arrive.

{{ config(
    materialized='materialized_view',
    cluster=var('cluster', 'quickstart'),
    indexes=[{'columns': ['url'], 'name': 'idx_pageview_counts_url'}]
) }}

SELECT
    url,
    COUNT(*) AS total_views,
    COUNT(DISTINCT user_id) AS unique_users,
    MAX(viewed_at) AS last_viewed_at
FROM {{ ref('stg_pageviews') }}
GROUP BY url
