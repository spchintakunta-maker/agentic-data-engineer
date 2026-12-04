{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key='order_id') }}

with affected_orders as (
    select distinct order_id
    from {{ ref('orders') }}
    where batch = {{ var('batch') | int }}
),
ranked_versions as (
    select o.order_id, o.amount,
           row_number() over (
               partition by o.order_id order by o.source_version desc, o.batch desc
           ) as position
    from {{ ref('orders') }} as o
    join affected_orders as a on a.order_id = o.order_id
)
select order_id, amount from ranked_versions where position = 1
