with customers as (

    select * from {{ ref('stg_customers') }}

),

orders as (

    select * from {{ ref('stg_orders') }}

),

customer_metrics as (

    select
        customer_id,
        count(*) as total_orders,
        sum(total_amount) as lifetime_value,
        avg(total_amount) as avg_order_value,
        min(order_date) as first_order_date,
        max(order_date) as last_order_date,
        datediff('day', min(order_date), current_date) as days_since_first_order,
        datediff('day', max(order_date), current_date) as days_since_last_order

    from orders

    group by customer_id

),

customer_segments as (

    select
        customer_id,
        total_orders,
        lifetime_value,
        case 
            when lifetime_value >= 10000 then 'Platinum'
            when lifetime_value >= 5000 then 'Gold'
            when lifetime_value >= 1000 then 'Silver'
            else 'Bronze'
        end as customer_tier,
        case 
            when days_since_last_order <= 30 then 'Active'
            when days_since_last_order <= 90 then 'At Risk'
            when days_since_last_order <= 180 then 'Dormant'
            else 'Lost'
        end as customer_status

    from customer_metrics

),

final as (

    select
        c.customer_key,
        c.customer_id,
        c.first_name,
        c.last_name,
        c.email,
        c.phone,
        concat(c.first_name, ' ', c.last_name) as full_name,
        date(c.created_at) as customer_since_date,
        cm.total_orders,
        cm.lifetime_value,
        cm.avg_order_value,
        cm.first_order_date,
        cm.last_order_date,
        cm.days_since_first_order,
        cm.days_since_last_order,
        cs.customer_tier,
        cs.customer_status,
        c.created_at,
        c.updated_at,
        current_timestamp as processed_at

    from customers c

    left join customer_metrics cm
        on c.customer_id = cm.customer_id

    left join customer_segments cs
        on c.customer_id = cs.customer_id

)

select * from final
