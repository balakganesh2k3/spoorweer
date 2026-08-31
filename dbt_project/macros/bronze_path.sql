{% macro bronze_path(source_pattern, filename_glob='dt=*/data.json') %}
  {%- if env_var('BRONZE_STORAGE_BACKEND', 'local') == 'azure' -%}
    az://bronze/{{ source_pattern }}/{{ filename_glob }}
  {%- else -%}
    ../data/bronze/{{ source_pattern }}/{{ filename_glob }}
  {%- endif -%}
{% endmacro %}