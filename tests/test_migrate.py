from hogares_ecuador.migrate import archivos_migracion


def test_migraciones_en_orden_e_ignora_otros_archivos(tmp_path):
    for nombre in ["10_b.sql", "02_a.sql", "notas.sql"]:
        (tmp_path / nombre).write_text("SELECT 1;", encoding="utf-8")
    (tmp_path / "admin").mkdir()
    (tmp_path / "admin" / "05_x.sql").write_text("SELECT 1;", encoding="utf-8")
    assert [p.name for p in archivos_migracion(tmp_path)] == ["02_a.sql", "10_b.sql"]


def test_numeros_de_migracion_unicos():
    numeros = [p.name[:2] for p in archivos_migracion()]
    assert len(numeros) == len(set(numeros))


def test_migraciones_no_tocan_esquemas_de_bancos():
    # meta / staging / marts son de benchmark-bancos (misma base): solo se nombran en comentarios.
    import re

    for p in archivos_migracion():
        sql = "\n".join(
            linea.split("--")[0] for linea in p.read_text(encoding="utf-8").splitlines()
        )
        sql = re.sub(r"\$q\$.*?\$q\$|'[^']*'", "", sql, flags=re.S)
        assert not re.search(r"\b(meta|staging|marts)\.", sql), p.name


def test_migraciones_no_escriben_en_ref():
    # ref es de empresas-ecuador (G3): este repo solo lo lee.
    import re

    for p in archivos_migracion():
        sql = "\n".join(
            linea.split("--")[0] for linea in p.read_text(encoding="utf-8").splitlines()
        )
        # El objeto modificado es de ref (REFERENCES ref.x dentro de una tabla de hogares sí vale).
        objetivo = (
            r"(CREATE\s+(OR\s+REPLACE\s+)?(TABLE|VIEW|INDEX|SEQUENCE)\s+(IF\s+NOT\s+EXISTS\s+)?"
            r"|ALTER\s+TABLE\s+(IF\s+EXISTS\s+)?|DROP\s+\w+\s+(IF\s+EXISTS\s+)?"
            r"|INSERT\s+INTO\s+|UPDATE\s+|DELETE\s+FROM\s+|TRUNCATE\s+(TABLE\s+)?)ref\."
        )
        assert not re.search(objetivo, sql, flags=re.I), p.name
        assert not re.search(r"CREATE\s+SCHEMA[^;]*\bref\b", sql, flags=re.I), p.name
