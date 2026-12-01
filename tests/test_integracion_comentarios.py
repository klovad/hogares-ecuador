"""Contrato de integración §4: todo objeto y columna del esquema hogares tiene COMMENT ON."""

import psycopg
import pytest

from hogares_ecuador.config.settings import DB_CONFIG

pytestmark = pytest.mark.integration


def test_todo_hogares_tiene_descripcion():
    with psycopg.connect(**DB_CONFIG) as conn:
        sin_tabla = conn.execute(
            """SELECT n.nspname || '.' || c.relname FROM pg_class c
               JOIN pg_namespace n ON n.oid = c.relnamespace
               WHERE n.nspname = 'hogares' AND c.relkind IN ('r', 'v')
                 AND obj_description(c.oid, 'pg_class') IS NULL"""
        ).fetchall()
        sin_columna = conn.execute(
            """SELECT c.table_name || '.' || c.column_name
               FROM information_schema.columns c
               JOIN information_schema.tables t USING (table_schema, table_name)
               WHERE c.table_schema = 'hogares' AND t.table_type = 'BASE TABLE'
                 AND col_description(format('%I.%I', c.table_schema, c.table_name)::regclass,
                                     c.ordinal_position) IS NULL"""
        ).fetchall()
    assert not sin_tabla and not sin_columna, (sin_tabla, sin_columna)


def test_reglas_error_sin_fallas():
    with psycopg.connect(**DB_CONFIG) as conn:
        reglas = conn.execute(
            "SELECT codigo, consulta FROM meta_hogares.regla_calidad WHERE activa AND severidad = 'ERROR'"
        ).fetchall()
        fallas = {
            c: conn.execute(f"SELECT count(*) FROM ({q}) x").fetchone()[0]
            for c, q in reglas
        }
    assert not {c: n for c, n in fallas.items() if n}, fallas
