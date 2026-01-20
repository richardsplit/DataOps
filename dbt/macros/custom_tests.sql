{% macro test_positive_values(model, column_name) %}

SELECT *
FROM {{ model }}
WHERE {{ column_name }} <= 0

{% endmacro %}


{% macro test_valid_email(model, column_name) %}

SELECT *
FROM {{ model }}
WHERE {{ column_name }} NOT LIKE '%@%.%'
   OR {{ column_name }} IS NULL

{% endmacro %}


{% macro test_date_range(model, column_name, start_date, end_date) %}

SELECT *
FROM {{ model }}
WHERE {{ column_name }} < '{{ start_date }}'
   OR {{ column_name }} > '{{ end_date }}'

{% endmacro %}
