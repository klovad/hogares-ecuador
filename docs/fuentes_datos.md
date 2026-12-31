# Fuentes de datos

Estado al 2026-11-30. La tabla de prioridades original está en
`../economia-ecuador-docs/dominios/hogares.md`. El perfil de cada fuente está en
`docs/fuentes/` y el modelo en `docs/modelo_propuesto.md`.

| Fuente (clave en `fuentes/`) | Perfil | Tablas de consumo | Cargado |
|---|---|---|---|
| `inec_proyecciones` | `inec_proyecciones.md` | `fact_poblacion_anual`, `vw_poblacion_canton_anio` | 221 cantones × 2010–2035, 2,32 M filas |
| `bce_remesas` | `bce_remesas.md` | `fact_remesas_mes`, `fact_remesas_entidad_mes`, `dim_entidad_remesa`, `dim_pais_reportado`, `vw_remesas_canton_mes`, `vw_remesas_pais_mes` | 2025-01 a 2026-06; 234.453 + 476 filas; 210 de 211 países en `ref.dim_pais` (Kosovo no tiene código ISO) |
| `mies_bonos` | `mies_bonos.md` | `fact_transferencia_mes`, `dim_beneficio`, `vw_transferencias_canton_mes` | sep-2026 (1,58 M beneficiarios → 410.706 grupos). `PRIMER_ANIO` = 2026 limita los meses que se descubren |
| `registro_social` | `registro_social.md` | `fact_registro_social_corte`, `dim_categoria` | corte 2026-01-06: 2,8 M celdas, 3,45 M hogares; 101 categorías |
| `bce_iem_salarios` | `bce_iem_salarios.md` | `fact_salario_mes`, `vw_salario_real_mes` | 2002-01 a 2026-10, desde 21 ediciones de la IEM |
| `inec_canasta` | `inec_canasta.md` | `fact_canasta_mes` | serie nacional desde nov-1982 (con meses sin dato hasta 1993) y detalle por dominio de sep y oct-2026 |
| `inec_ipc` | `inec_ipc.md` | `dim_ccif`, `puente_ccif_1999_2018`, `fact_ipc_ponderacion`, `fact_ipc_indice_mes`, `fact_ipc_incidencia_mes`, `fact_ipc_empalme`, `vw_ipc_variacion_mes` | base jul 2025 – jun 2026; índices hasta oct-2026 (371.278; índice general desde ene-1969) |
| `inec_enemdu` | `inec_enemdu.md` | `fact_enemdu_persona`, `fact_enemdu_hogar`, `fact_indicador_periodo`, `dim_periodo_encuesta`, `vw_indicador_vigente` | anual 2025 y diciembre 2025 |
| `inec_censo` | `inec_censo_2022.md` | `fact_censo_canton_variable`, `fact_censo_canton_analfabetismo`, `dim_pais_reportado`, `vw_censo_poblacion_canton`, `vw_censo_nbi_canton`, `vw_censo_deficit_habitacional_canton`, `vw_censo_analfabetismo_canton`, `vw_censo_emigrantes_canton_pais` | 16.938.986 personas (= población censada oficial), 221 cantones |

Comando: `uv run hogares-ecuador actualizar [--fuentes ...] [--sin-descarga]`.
