with orders as (

    select * from {{ ref('fact_orders') }}

),

daily_metrics as (

    select
        order_date_key as date,
        count(*) as total_orders,
        count(distinct customer_key) as unique_customers,
        sum(quantity) as total_quantity,
        sum(total_amount) as total_revenue,
        avg(total_amount) as avg_order_value,
        min(total_amount) as min_order_value,
        max(total_amount) as max_order_value,
        stddev(total_amount) as stddev_order_value,
        
        -- Order status breakdown
        sum(case when status = 'completed' then 1 else 0 end) as completed_orders,
        sum(case when status = 'pending' then 1 else 0 end) as pending_orders,
        sum(case when status = 'cancelled' then 1 else 0 end) as cancelled_orders,
        
        -- Value category breakdown
        sum(case when order_value_category = 'High Value' then 1 else 0 end) as high_value_orders,
        sum(case when order_value_category = 'Medium Value' then 1 else 0 end) as medium_value_orders,
        sum(case when order_value_category = 'Low Value' then 1 else 0 end) as low_value_orders,

        -- Time of day breakdown
        sum(case when order_time_of_day = 'Morning' then 1 else 0 end) as morning_orders,
        sum(case when order_time_of_day = 'Afternoon' then 1 else 0 end) as afternoon_orders,
        sum(case when order_time_of_day = 'Evening' then 1 else 0 end) as evening_orders,
        sum(case when order_time_of_day = 'Night' then 1 else 0 end) as night_orders

    from orders

    group by order_date_key

),

period_comparisons as (

    select
        date,
        total_orders,
        total_revenue,
        avg_order_value,
        unique_customers,
        
        -- Previous day comparison
        lag(total_orders, 1) over (order by date) as prev_day_orders,
        lag(total_revenue, 1) over (order by date) as prev_day_revenue,
        lag(avg_order_value, 1) over (order by date) as prev_day_aov,
        
        -- Previous week comparison
        lag(total_orders, 7) over (order by date) as prev_week_orders,
        lag(total_revenue, 7) over (order by date) as prev_week_revenue,
        lag(avg_order_value, 7) over (order by date) as prev_week_aov,
        
        -- Month to date totals
        sum(total_orders) over (
            partition by date_part('month', date), date_part('year', date)
            order by date
            rows between unbounded preceding and current row
        ) as mtd_orders,
        
        sum(total_revenue) over (
            partition by date_part('month', date), date_part('year', date)
            order by date
            rows between unbounded preceding and current row
        ) as mtd_revenue

    from daily_metrics

),

final as (

    select
        date,
        total_orders,
        unique_customers,
        total_quantity,
        total_revenue,
        avg_order_value,
        min_order_value,
        max_order_value,
        stddev_order_value,
        completed_orders,
        pending_orders,
        cancelled_orders,
        high_value_orders,
        medium_value_orders,
        low_value_orders,
        morning_orders,
        afternoon_orders,
        evening_orders,
        night_orders,
        
        -- Day over day growth
        case 
            when prev_day_orders > 0 
            then round(((total_orders - prev_day_orders) * 100.0 / prev_day_orders), 2)
            else null
        end as orders_dod_growth_pct,
        
        case 
            when prev_day_revenue > 0 
            then round(((total_revenue - prev_day_revenue) * 100.0 / prev_day_revenue), 2)
            else null
        end as revenue_dod_growth_pct,
        
        -- Week over week growth
        case 
            when prev_week_orders > 0 
            then round(((total_orders - prev_week_orders) * 100.0 / prev_week_orders), 2)
            else null
        end as orders_wow_growth_pct,
        
        case 
            when prev_week_revenue > 0 
            then round(((total_revenue - prev_week_revenue) * 100.0 / prev_week_revenue), 2)
            else null
        end as revenue_wow_growth_pct,

        mtd_orders,
        mtd_revenue,

        current_timestamp as processed_at

    from period_comparisons

    order by date desc

)

select * from final
