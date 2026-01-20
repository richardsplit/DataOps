with source as (

    select * from {{ source('raw_data', 'orders') }}

),

renamed as (

    select
        order_id,
        customer_id,
        product_id,
        quantity,
        unit_price,
        total_amount,
        order_date,
        status,
        {{ dbt_utils.generate_surrogate_key(['order_id']) }} as order_key

    from source

),

casted as (

    select
        order_id,
        customer_id,
        product_id,
        cast(quantity as integer) as quantity,
        cast(unit_price as decimal(10,2)) as unit_price,
        cast(total_amount as decimal(10,2)) as total_amount,
        cast(order_date as timestamp) as order_date,
        status,
        order_key

    from renamed

),

validated as (

    select
        order_key,
        order_id,
        customer_id,
        product_id,
        quantity,
        unit_price,
        total_amount,
        order_date,
        status,
        (quantity * unit_price) as calculated_total_amount

    from casted

    where order_id is not null
      and customer_id is not null
      and product_id is not null
      and quantity > 0
      and unit_price > 0
      and total_amount > 0

),

final as (

    select
        order_key,
        order_id,
        customer_id,
        product_id,
        quantity,
        unit_price,
        total_amount,
        case 
            when abs(total_amount - calculated_total_amount) > 0.01 then calculated_total_amount
            else total_amount
        end as total_amount,
        order_date,
        status,
        date(order_date) as order_date_key

    from validated

)

select * from final
