"""Tests de los parsers con datos sintéticos que reproducen el formato real de cada fuente
(docs/fuentes/*.md). No usan red ni base."""

import io

import pandas as pd
import pytest
from nucleo_ecuador.refresco import sentencias

from hogares_ecuador.fuentes.bce_iem_salarios import parser as iem
from hogares_ecuador.fuentes.bce_remesas import parser as rem
from hogares_ecuador.fuentes.inec_canasta import (
    parsear_dominios,
    parsear_serie,
    version,
)
from hogares_ecuador.fuentes.inec_censo import VARIABLES, contar, paises
from hogares_ecuador.fuentes.inec_censo import catalogo as catalogo_censo
from hogares_ecuador.fuentes.inec_enemdu import personas
from hogares_ecuador.fuentes.inec_ipc import parser as ipc
from hogares_ecuador.fuentes.inec_proyecciones import parser as proy
from hogares_ecuador.fuentes.mies_bonos import ENCABEZADO as MIES_ENC
from hogares_ecuador.fuentes.mies_bonos import agregar
from hogares_ecuador.fuentes.registro_social import catalogo
from hogares_ecuador.nucleo import dominios
from hogares_ecuador.nucleo.geografia import ResolutorDPA, Ubicacion, normalizar_codigo
from hogares_ecuador.nucleo.reporte import leer_bloque_texto


def test_normalizar_codigo_restituye_ceros():
    assert normalizar_codigo("10851", "PARROQUIA") == "010851"
    assert normalizar_codigo("901", "CANTON") == "0901"
    assert normalizar_codigo(" 170150 ", "PARROQUIA") == "170150"


def test_resolutor_usa_correspondencia_y_no_infiere():
    r = ResolutorDPA.__new__(ResolutorDPA)
    r.parroquias = {"141350": (10, 413), "170150": (11, 402)}
    r.cantones = {"1401": 401, "1702": 402}
    r.correspondencias = {"140157": "141350"}
    assert r.resolver(Ubicacion("PARROQUIA", "170150")) == (402, 11, "RESUELTA")
    # código histórico: parroquia y cantón vigentes, no el cantón que publica la fuente
    assert r.resolver(
        Ubicacion("PARROQUIA", "140157", codigo_canton_fuente="1401")
    ) == (413, 10, "RESUELTA_POR_CORRESPONDENCIA")
    # sin correspondencia: conserva el cantón de la fuente, sin parroquia
    assert r.resolver(
        Ubicacion("PARROQUIA", "170299", codigo_canton_fuente="1702")
    ) == (402, None, "CODIGO_SIN_EQUIVALENTE_DPA")


def test_dominios_normaliza_nombres_de_las_fuentes():
    assert dominios.codigo("Región Costa") == "COSTA"
    assert dominios.codigo("RSierra") == "SIERRA"
    assert dominios.codigo("Sto Domingo") == "SANTO_DOMINGO"
    assert dominios.codigo("Santo Domingo de los Colorados") == "SANTO_DOMINGO"
    assert dominios.codigo("GUAYAQUIL") == "GUAYAQUIL"
    with pytest.raises(ValueError):
        dominios.codigo("Galápagos")


def test_sentencias_de_refresco(tmp_path):
    f = tmp_path / "r.sql"
    f.write_text(
        "-- encabezado\n\nINSERT INTO a SELECT 1;\n\n-- solo comentario\n\nDELETE FROM b;\n",
        encoding="utf-8",
    )
    assert sentencias(f) == ["INSERT INTO a SELECT 1", "DELETE FROM b"]


def test_proyecciones_hoja_34():
    filas = [[None] * 12 for _ in range(16)]
    filas[12][1:6] = [
        "Código Provincia",
        "Provincia",
        "Código Cantón",
        "Cantón",
        "Edad",
    ]
    filas[12][6] = "Estimaciones "
    filas[13][6], filas[13][9] = "2010", None
    filas[14][6], filas[14][9] = "Urbano", "Rural"
    filas[15][6:12] = ["Hombre", "Mujer", "Total", "Hombre", "Mujer", "Total"]
    filas.append(
        [None, "01", "Azuay", "0101", "Cuenca", "0", "3", "2", "5", "1", "1", "2"]
    )
    filas.append(
        [
            None,
            "01",
            "Azuay",
            "0101",
            "Cuenca",
            "100 y más",
            "1",
            "0",
            "1",
            "0",
            "0",
            "0",
        ]
    )
    filas.append(
        [None, "01", "Azuay", "0101", "Cuenca", "Total", "9", "9", "18", "9", "9", "18"]
    )
    filas.append([None, "Total Nacional"] + [None] * 10)
    out = proy.parsear(pd.DataFrame(filas, dtype=object), "2024", "x.xlsx")
    assert len(out) == 8  # 2 edades × 2 áreas × 2 sexos; sin Total
    assert set(out.tipo_cifra) == {"ESTIMACION"} and set(out.sexo) == {
        "Hombre",
        "Mujer",
    }
    assert (
        out[
            (out.edad == "0") & (out.area == "Urbano") & (out.sexo == "Hombre")
        ].poblacion_n.item()
        == 3
    )
    assert proy.edad_simple("100 y más") == 100


def test_remesas_tipa_y_restituye_codigos():
    df = pd.DataFrame([["2025", "07", "III", "REMESAS DE TRABAJADORES", "RECIBIDAS", "BANCOS", "AMÉRICA",
                        "840", "ESTADOS UNIDOS", "COSTA", "09", "GUAYAS", "901", "GUAYAQUIL", "90112",
                        "TARQUI", "URBANO", "2747,74", "13"]], columns=rem.ENCABEZADO_UBICACION)  # fmt: skip
    out, rech = rem.parsear_ubicacion(df, "r.csv")
    assert not rech
    fila = out.iloc[0]
    assert (fila.codigo_parroquia, fila.codigo_canton, fila.monto_usd, fila.mes) == (
        "090112",
        "0901",
        2747.74,
        7,
    )


def test_remesas_rechaza_valores_no_numericos():
    df = pd.DataFrame([["2025", "07", "III", "ENVIADAS", "BANCOS", "BANCO X", "abc", "1"]],
                      columns=rem.ENCABEZADO_ENTIDAD)  # fmt: skip
    out, rech = rem.parsear_entidad(df, "e.csv")
    assert out.empty and rech[0].motivo == "VALOR_NO_NUMERICO"


def test_mies_agrega_beneficiarios_y_restituye_ceros():
    fila = ["Zona 6", "UD 6", "1", "AZUAY", "108", "SANTA ISABEL", "10851", "ABDON CALDERON", "RURAL",
            "PENSION MIS MEJORES AÑOS", "78", "HOMBRE", " ", " ", "Mestizo(a)"]  # fmt: skip
    out = agregar(pd.DataFrame([fila, fila], columns=MIES_ENC), 2026, 9, "m.csv")
    assert len(out) == 1 and out.beneficiarios_n.item() == 2
    assert (
        out.codigo_parroquia.item() == "010851" and out.codigo_canton.item() == "0108"
    )


def test_registro_social_catalogo(tmp_path):
    p = tmp_path / "dd.xlsx"
    hoja1 = pd.DataFrame([["", "REPORTE"]])
    hoja2 = pd.DataFrame([[None, "Código", "Descripción", "Categorías", "Descripción de la categoría"],
                          [None, "s4_ho22", "TV cable", "1", "Si"], [None, None, None, "2", "No"],
                          [None, None, None, "-1", "Pregunta que ya no se recopila"]])  # fmt: skip
    with pd.ExcelWriter(p) as w:
        hoja1.to_excel(w, sheet_name="Diccionario", index=False, header=False)
        hoja2.to_excel(w, sheet_name="Catalogo", index=False, header=False)
    cat = catalogo(p)
    assert (
        "registro_social",
        "s4_ho22",
        "-1",
        "Pregunta que ya no se recopila",
    ) in cat and len(cat) == 3


def _diccionario_censo(ruta, **celdas):
    hojas = {"Vivienda": "1. Vivienda", "Hogar": "2. Hogar", "Mortalidad": "3. Mortalidad",
             "Emigracion": "4. Emigración", "Población": "5. Población"}  # fmt: skip
    with pd.ExcelWriter(ruta) as w:
        for clave, titulo in hojas.items():
            filas = [
                [v, "n", "p", celdas.get(v, "1 Sí\n2 No")] for v in VARIABLES[clave][1]
            ]
            pd.DataFrame([["INEC", None, None, None], *filas]).to_excel(
                w, sheet_name=titulo, index=False, header=False
            )
    return ruta


def test_censo_diccionario(tmp_path):
    cat = catalogo_censo(_diccionario_censo(
        tmp_path / "d.xlsx", M03="0-120\n0 Menores de 1 año\n999 Se ignora", P03="0 -120\n0 Menores de 1 año",
        E01="2010-2023\n9999. Se ignora", E04="De acuerdo al Código Uniforme\n999999 Se ignora",
        GEDAD="2 De 1 a 4 años \n22 100 años o más\n"))  # fmt: skip
    assert {c: d for (v, c), d in cat.items() if v == "M03"} == {"0": "Menores de 1 año", "999": "Se ignora"}  # fmt: skip
    assert cat["E01", "9999"] == "Se ignora" and cat["NBI", "1"] == "Sí"
    assert (
        cat["GEDAD", "2"] == "De 1 a 4 años" and cat["GEDAD", "22"] == "100 años o más"
    )
    assert not any(v == "E04" for v, _ in cat)


@pytest.mark.parametrize("celda", ["1 Sí\nsin código", "1 Sí\n1 No"])
def test_censo_diccionario_no_adivina(tmp_path, celda):
    with pytest.raises(ValueError, match="V01"):
        catalogo_censo(_diccionario_censo(tmp_path / "d.xlsx", V01=celda))


def test_censo_paises(tmp_path):
    p = tmp_path / "a.xlsx"
    pd.DataFrame([["INEC", None, None, None], ["CÓDIGO", "DESCRIPCIÓN", None, "CÓDIGO"],
                  [881032, "ARGENTINA ", None, 8810], [999999, "SE IGNORA", None, None],
                  ["Elaboración: INEC", None, None, None]]).to_excel(p, sheet_name="PAÍSES", index=False, header=False)  # fmt: skip
    assert paises(p) == {("E04", "881032"): "ARGENTINA", ("E04", "999999"): "SE IGNORA"}


def test_censo_cuenta_y_cruza_analfabetismo_con_edad():
    csv = (
        "CANTON;AUR;GEDAD;ANALF;OTRA\n"
        "0101;1;4;1;x\n0101;1;5;1;x\n0101;1;5;2;x\n0101;1;5;2;x\n0101;2;1; ;x\n"
    ).encode("latin-1")
    c, cruce = contar(io.BytesIO(csv), ["GEDAD", "ANALF"])
    assert c["0101", "1", "_TOTAL", ""] == 4 and c["0101", "1", "ANALF", "1"] == 2
    assert cruce == {("0101", "1", "4", "1"): 1, ("0101", "1", "5", "1"): 1,
                     ("0101", "1", "5", "2"): 2, ("0101", "2", "1", ""): 1}  # fmt: skip
    assert not contar(io.BytesIO(csv), ["GEDAD"])[1]


def test_iem_422_marcas_de_nota_y_registro_oficial():
    df = pd.DataFrame([
        ["4.2.2. SALARIO UNIFICADO", None, None, None, None, None],
        ["Período", None, "Remuneraciones Unificadas", "Décimo tercera remuneración", "Décimo cuarta remuneración", "TOTAL"],
        ["2012", "Enero (2)", "292", None, None, "292"],
        [None, "Diciembre", "292", "292", None, "584"],
        ["2013", "Enero", "318.00 (3)", None, None, "318"],
        ["(2) Salario Básico Unificado, Registro Oficial # 618 Suplemento de 13 de enero de 2012.", None, None, None, None, None],
        ["(3) Salario Básico Unificado, Registro Oficial # 867 Suplemento de 10 de enero de 2013.", None, None, None, None, None],
    ], dtype=object)  # fmt: skip
    out = iem.parsear(df, 1940, "m1940/IEM-422.xls")
    assert list(out.sbu_usd) == [292.0, 292.0, 318.0]
    assert (
        out[out.anio == 2012]
        .registro_oficial.iloc[0]
        .startswith("Registro Oficial  # 618")
        or "618" in out[out.anio == 2012].registro_oficial.iloc[0]
    )
    assert "867" in out[out.anio == 2013].registro_oficial.iloc[0]
    assert out[(out.anio == 2012) & (out.mes == 12)].decimo_tercero_usd.item() == 292.0


def test_iem_nota_sin_marca_se_asigna_por_fecha():
    df = pd.DataFrame([
        ["Período (2)", None, "Remuneraciones Unificadas", "TOTAL"],
        ["2026", "Enero", "482", "482"],
        ["(2) Salario Básico Unificado, Boletín Diario Suplemento # 187 de 18 de diciembre de 2025.", None, None, None],
    ], dtype=object)  # fmt: skip
    out = iem.parsear(df, 2096, "x")
    assert "187" in out.registro_oficial.item()


REPORTE_CANASTA = """﻿"CUADRO N° 2",,,,
"COSTO",,,,
,,,,
"Nivel","Cód.","Descripción","Guayaquil","Nacional",
"General","0","Costo total CFBC","845.9","833.8",
"Grupo","01","Alimentos y bebidas","359.7","360.1",
,,,,
"Fuente: Canasta",,,,
"""


def test_reporte_lee_solo_el_bloque_de_datos():
    df = leer_bloque_texto(REPORTE_CANASTA, ("Nivel",))
    assert (
        list(df.columns) == ["Nivel", "Cód.", "Descripción", "Guayaquil", "Nacional"]
        and len(df) == 2
    )


def test_canasta_dominios_y_version():
    out = parsear_dominios(REPORTE_CANASTA, 2026, 9, "c.zip")
    assert set(out.dominio) == {"GUAYAQUIL", "NACIONAL"} and set(
        out.version_canasta
    ) == {"CFBC 2026"}
    assert version(2026, 6) == "CFB 1982"


def test_canasta_serie_omite_meses_sin_dato():
    texto = '"Periodo","Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre",\n"1982",,,,,,,,,,,"401.5","-",\n'
    out = parsear_serie(texto, "c.zip")
    assert (
        len(out) == 1
        and out.mes.item() == 11
        and out.version_canasta.item() == "CFB 1982"
    )


def test_ipc_codigos_y_padres():
    assert (
        ipc.codigo("Total") == "0"
        and ipc.padre("01") == "0"
        and ipc.padre("0111101") == "01111"
    )
    assert ipc.nivel("división") == "División"
    with pytest.raises(ValueError):
        ipc.padre("011111")


def test_ipc_indices_ccif_formato_ancho():
    texto = '"Nivel","CCIF","Descripción CCIF","Ponderación","jul-26","ago-26"\n"General","Total","Índice general","1","100.79","100.84"\n"Producto","0111101","Arroz","0.0139","97.5","97.3"\n'
    out = ipc.indices_ccif(texto, "MENSUAL", "Nacional", "t.zip")
    assert len(out) == 4 and set(out.codigo_ccif) == {"0", "0111101"}
    assert out[(out.codigo_ccif == "0") & (out.mes == 8)].indice.item() == 100.84


def test_ipc_dominio_de_ruta():
    ruta = "DECON_05_IPC_ind_var_emp_CCIF_dom_2026_07/DECON_05_IPC_ind_var_emp_Sto.Domingo_CCIF_2026_07/1.Índice.csv"
    assert dominios.codigo(ipc.dominio_de_ruta(ruta)) == "SANTO_DOMINGO"


def test_enemdu_personas_tipa_y_marca_no_informa():
    base = {"area": "1", "ciudad": "10150", "estrato": "2713", "upm": "u", "id_vivienda": "v", "id_hogar": "h",
            "id_persona": "p1", "periodo": "202506", "p02": "1", "p03": "64", "nnivins": "3", "condact": "1",
            "empleo": "1", "desempleo": " ", "secemp": "1", "rama1": "3", "grupo1": "5", "p40": "111",
            "ingrl": "999999", "ingpc": "200", "pobreza": "0", "epobreza": "0", "fexp": "14,84"}  # fmt: skip
    df = pd.DataFrame([base]).apply(lambda c: c.str.strip())
    out = personas(df, "ANUAL", "2025", "e.zip").iloc[0]
    assert out.codigo_parroquia == "010150" and out.clase_ciiu == "0111"
    assert out.ingreso_laboral_no_informa and pd.isna(out.ingreso_laboral_usd)
    assert (
        out.fexp == pytest.approx(14.84)
        and bool(out.empleo)
        and not bool(out.desempleo)
    )
