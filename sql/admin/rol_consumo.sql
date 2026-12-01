-- Otorga al grupo de lectura del ecosistema (marts_lectura, creado por
-- benchmark-bancos/sql/admin/rol_lectura.sql) acceso a los esquemas de consumo de este repo.
-- Solo hace falta si marts_lectura se creó DESPUÉS de aplicar sql/01; si no, sql/01 ya lo hizo.
-- Ejecutar con el rol dueño de los esquemas (el del ETL) o un superusuario:
--
--   & "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h localhost -U bp_etl -d benchmark_cartera_depositos `
--       -f sql/admin/rol_consumo.sql

GRANT USAGE ON SCHEMA hogares TO marts_lectura;
GRANT SELECT ON ALL TABLES IN SCHEMA hogares TO marts_lectura;
ALTER DEFAULT PRIVILEGES IN SCHEMA hogares GRANT SELECT ON TABLES TO marts_lectura;
