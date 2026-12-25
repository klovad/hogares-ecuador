from nucleo_ecuador.revision_sql import problemas

from hogares_ecuador.config.settings import SQL_DIR


def test_migraciones_solo_escriben_en_los_esquemas_del_repositorio():
    # Números únicos, sin escrituras en `ref` ni uso de los esquemas de benchmark-bancos.
    assert problemas(SQL_DIR) == []
