with source as (

    select * from {{ source('raw_data', 'customers') }}

),

renamed as (

    select
        customer_id,
        trim(first_name) as first_name,
        trim(last_name) as last_name,
        lower(trim(email)) as email,
        trim(phone) as phone,
        created_at,
        updated_at,
        {{ dbt_utils.generate_surrogate_key(['customer_id']) }} as customer_key

    from source

),

casted as (

    select
        customer_id,
        first_name,
        last_name,
        email,
        phone,
        cast(created_at as timestamp) as created_at,
        cast(updated_at as timestamp) as updated_at,
        customer_key

    from renamed

),

final as (

    select
        customer_key,
        customer_id,
        first_name,
        last_name,
        email,
        phone,
        created_at,
        updated_at

    from casted

    where customer_id is not null
      and email is not null

)

select * from final
