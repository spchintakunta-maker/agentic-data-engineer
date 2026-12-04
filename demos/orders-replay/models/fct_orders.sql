{{ config(materialized='incremental',
          incremental_strategy=var('strategy'),
          unique_key='order_id') }}

select order_id, amount
from {{ ref('orders') }}
where batch = {{ var('batch') | int }}
