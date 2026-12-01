-- SAL_K1 tolera redondeo: la IEM de 2006 publica el SBU de 2004 como 135,62604 (ene–ago) y
-- 135,63 (sep–dic) en la misma edición. Es redondeo de la fuente, no dos salarios distintos;
-- los valores se guardan tal cual y la regla exige una diferencia máxima de 0,01 USD.
UPDATE meta_hogares.regla_calidad
SET descripcion = 'Un solo SBU por año (se tolera una diferencia de redondeo de hasta 0,01 USD)',
    consulta = $q$SELECT fecha_id / 10000 AS anio, min(sbu_usd), max(sbu_usd)
                 FROM hogares.fact_salario_mes GROUP BY 1
                 HAVING max(sbu_usd) - min(sbu_usd) > 0.01$q$
WHERE codigo = 'SAL_K1';
