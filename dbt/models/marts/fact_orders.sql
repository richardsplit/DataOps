with orders as (

    select * from {{ ref('stg_orders') }}

),

customers as (

    select * from {{ ref('stg_customers') }}

),

enriched as (

    select
        o.order_key,
        o.order_id,
        o.customer_id,
        o.product_id,
        o.quantity,
        o.unit_price,
        o.total_amount,
        o.order_date,
        o.status,
        o.order_date_key,
        c.customer_key,
        
        -- Date dimensions
        date_part('year', o.order_date) as order_year,
        date_part('quarter', o.order_date) as order_quarter,
        date_part('month', o.order_date) as order_month,
        date_part('day', o.order_date) as order_day,
        date_part('dayofweek', o.order_date) as order_day_of_week,
        date_part('dayofyear', o.order_date) as order_day_of_year,
        
        -- Business metrics
        case 
            when o.total_amount >= 1000 then 'High Value'
            when o.total_amount >= 500 then 'Medium Value'
            else 'Low Value'
        end as order_value_category,
        
        case 
            when o.quantity >= 10 then 'Bulk Order'
            when o.quantity >= 5 then 'Medium Order'
            else 'Small Order'
        end as order_size_category,

        -- Time-based flags
        case 
            when date_part('hour', o.order_date) between 6 and 11 then 'Morning'
            when date_part('hour', o.order_date) between 12 and 17 then 'Afternoon'
            when date_part('hour', o.order_date) between 18 and 21 then 'Evening'
            else 'Night'
        end as order_time_of_day,

        current_timestamp as processed_at

    from orders o

    inner join customers c
        on o.customer_id = c.customer_id

),

final as (

    select
        order_key,
        order_id,
        customer_key,
        product_id,
        quantity,
        unit_price,
        total_amount,
        order_date,
        order_date_key,
        status,
        order_year,
        order_quarter,
        order_month,
        order_day,
        order_day_of_week,
        order_day_of_year,
        order_value_category,
        order_size_category,
        order_time_of_day,
        processed_at

    from enriched

    where order_key is not null
      and customer_key is not null

)

select * from final
