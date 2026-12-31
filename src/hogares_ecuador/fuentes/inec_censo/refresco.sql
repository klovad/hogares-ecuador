-- País de destino de los emigrantes (E04) → dim_pais_reportado, desde el catálogo ya cargado en
-- dim_categoria. Separador entre sentencias: ";" seguido de una línea en blanco.

-- Los tres últimos dígitos son el código numérico de Naciones Unidas (anexo de clasificadores
-- del censo). Primero ref.dim_pais y, si no aparece, ref.alias_codigo_pais.
-- No son un solo país: los grupos residuales, 882830 (Islas del Canal) y 882891 (Serbia y
-- Montenegro), que Naciones Unidas dividió en códigos nuevos.
INSERT INTO hogares.dim_pais_reportado AS d (fuente, codigo_reportado, nombre_reportado,
    pais_id, estado_resolucion)
SELECT c.fuente, c.codigo, c.descripcion,
       CASE WHEN g.codigo IS NULL THEN coalesce(p.pais_id, a.pais_id) END,
       CASE WHEN g.codigo IS NOT NULL THEN 'AGREGADO_NO_PAIS'
            WHEN p.pais_id IS NOT NULL THEN 'RESUELTA'
            WHEN a.pais_id IS NOT NULL THEN 'RESUELTA_POR_ALIAS'
            ELSE 'NO_RESUELTA' END
FROM hogares.dim_categoria c
LEFT JOIN (VALUES ('881901'), ('882830'), ('882891'), ('882902'), ('883903'), ('884904'),
                  ('885905'), ('889898')) g (codigo) ON g.codigo = c.codigo
LEFT JOIN ref.dim_pais p ON p.codigo_numerico = right(c.codigo, 3)
LEFT JOIN ref.alias_codigo_pais a ON a.codigo_numerico = right(c.codigo, 3)
WHERE c.fuente = 'inec_censo' AND c.variable = 'E04'
ON CONFLICT (fuente, codigo_reportado) DO UPDATE
SET nombre_reportado = EXCLUDED.nombre_reportado, pais_id = EXCLUDED.pais_id,
    estado_resolucion = EXCLUDED.estado_resolucion
WHERE (d.nombre_reportado, d.pais_id, d.estado_resolucion)
      IS DISTINCT FROM (EXCLUDED.nombre_reportado, EXCLUDED.pais_id, EXCLUDED.estado_resolucion);
