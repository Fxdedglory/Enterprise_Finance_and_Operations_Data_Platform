{% macro watermark_filter(column_name) -%}
    {% if is_incremental() %}
        where {{ column_name }} >= (
            select coalesce(max({{ column_name }}), '1900-01-01'::timestamp_ntz)
            from {{ this }}
        )
    {% endif %}
{%- endmacro %}

