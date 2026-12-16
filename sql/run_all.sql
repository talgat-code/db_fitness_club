\set ON_ERROR_STOP on
\encoding UTF8
\i 01_create_database.sql
\connect fitclub
\encoding UTF8
\i 02_tables.sql
\i 03_data.sql
\i 04_alter_update_delete.sql
\i 09_functions_trigger.sql
\i 11_roles.sql
\i 12_reports.sql
\echo OK
