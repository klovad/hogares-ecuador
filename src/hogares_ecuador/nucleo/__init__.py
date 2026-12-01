"""Utilidades comunes a todas las fuentes: red con reintentos, registro en
meta_hogares.source_files, carga COPY + CDC a staging, calidad y normalización de nombres.

Portado de empresas-ecuador. La resolución de nombres geográficos usa ref.alias_geografia,
que vive en la misma base (su dueño es empresas-ecuador).
"""
