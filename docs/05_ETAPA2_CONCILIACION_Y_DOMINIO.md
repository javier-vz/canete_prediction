# Etapa 2 — Conciliación documental y auditoría del dominio común

**Estado: implementada la auditoría; identificación institucional y decisión territorial pendientes.**

## Qué se sabe y qué no

El archivo `sitios_unificados_con_latlon.csv` contiene **188 registros anteriores a las visitas de validación de Dina**, según confirmación del equipo. Sus cuatro campos (`x`, `y`, `lat`, `lon`) **no contienen nombres, fechas individuales, identificadores del MINCUL ni identificadores del PAVC**. El equipo informa que el conjunto incluye registros de ambas fuentes, pero eso no permite atribuir documentalmente cada fila.

Las capas SIGDA `delimitados(1).kmz` y `declarados(1).kmz` se preservan por separado. Sus atributos están dentro de la descripción HTML del KML, no solo en `Name`: la primera contiene `nomb_map`, `clas_map`, `estado_l`, `resol`, etc.; la segunda utiliza, entre otros, `nombre_map`, `resolucion`, `departamen`, `provincia` y `distrito`. El script **extrae esos atributos del original**, con referencia al archivo y su SHA-256, para que el equipo haga la conciliación por nombre, código y documentación.

Una coincidencia a ≤100 m puede significar una representación distinta del mismo sitio, varios puntos en un polígono, o proximidad sin identidad. Un registro situado a más de 100 m puede seguir siendo ministerial si falta delimitación, si el punto usa otra geometría o si el catastro ha cambiado. Ninguna de las dos situaciones resuelve por sí sola la fuente. **Una coincidencia no prueba una duplicación ni la existencia de un sitio arqueológico independiente.**

## Procedimiento ejecutable

Después de completar los scripts 00–04, ejecutar:

```bat
python scripts\05_conciliar_fuentes.py
python scripts\06_auditar_dominio.py
python scripts\07_validar_revision.py
python -m unittest discover -s tests -v
```

La Etapa 2 genera archivos privados en `data/private/derived/`:

- `02_mincul_candidatos_PRIVADO.csv`: todos los candidatos ministeriales a ≤100 m y el registro ministerial más cercano por capa como **contexto, no como atribución**. Incluye nombres y referencias originales.
- `02_correspondencias_excel_PRIVADO.csv`: enlaces ≤2 m entre puntos previos y coordenadas de las hojas **Puntos Ale** y **Puntos Dina** del Excel de prospección. **No incluye** los vértices de `Cuadros zonas` como presencias nuevas. La hoja no certifica por sí sola autoría, fecha ni naturaleza de los registros.
- `02_revision_fuentes_EDITABLE_PRIVADA.csv`: **plantilla para revisión humana**, con identificador de cada uno de los 188 registros. Se crea únicamente si no existe; la ejecución posterior **no borra las decisiones manuscritas**.
- `02_auditoria_cobertura_250m_PRIVADA.csv`: cantidad de centros de celdas de 50 m que caen dentro de cada celda de 250 m y discrepancias en incidencia de registros; no constituye aún una comparación predictiva.

Los reportes agregados son `reports/private/05_conciliacion_documental_PENDIENTE.json`, `06_auditoria_dominio_CANDIDATO.json` y `07_validacion_revision_PENDIENTE.json`. Ningún CSV de registro ni reporte de análisis se versiona públicamente.

## Resultados de la ejecución inicial

| Indicador | Resultado |
|---|---:|
| Registros previos | 188 |
| Registros con al menos una geometría MINCUL a ≤100 m | 26 |
| Filas de candidatos MINCUL dentro de 100 m | 33 |
| Registros sin candidato MINCUL a 100 m | 162 |
| Registros con enlace por coordenadas a `Puntos Dina` | 64 |
| Registros con enlace por coordenadas a `Puntos Ale` | 0 |
| Celdas gruesas (250 m) | 12 826 |
| Celdas gruesas con 25 centros de 50 m dentro | 12 803 |
| Celdas gruesas con cobertura parcial | 23 |
| Centros finos en dominio grueso | 320 576 (801,44 km² nominales) |
| Celdas gruesas con discrepancia de presencia entre escalas | 53 |

Las 53 discrepancias se descomponen en **45 celdas marcadas directamente a 250 m sin presencia agregada desde 50 m** y **8 celdas con presencia agregada desde 50 m sin marca directa a 250 m**. Son discrepancias geométricas/de la definición de soporte y no se interpretan como hallazgos nuevos ni como rendimiento de modelos. Antes de compararlos se requiere fijar qué observación se cuenta como presencia, qué región se usa y cómo se tratan bordes y sitios representados por múltiples puntos.

## Cómo revisar el archivo editable

Para cada `record_id`, revisar el documento MINCUL o cuaderno PAVC, evitando adivinar la fuente desde la distancia. Los campos mínimos para una fila confirmada son:

- `institution_review_status`: `DOCUMENTED` (u otro estado pertinente).
- `institution_proposed`: `MINCUL`, `PAVC` o `DUAL`, solo si hay evidencia.
- `official_document_id_confirmed` y/o `pavc_document_id_confirmed` según corresponda.
- `evidence_document_reference`: referencia específica y comprobable de origen.
- `reviewer`, `review_date`, `record_type_confirmed` y, cuando proceda, `same_archaeological_site_as`.

Para casos sin evidencia, usar `UNRESOLVED_AFTER_REVIEW` y `UNKNOWN` con una nota explícita, en lugar de crear una atribución hipotética. Para una fila excluida, `EXCLUDED_AFTER_REVIEW` y justificación escrita. El script 07 verifica campos mínimos y **mantiene el bloqueo** mientras haya pendientes o errores. Incluso una revisión completa no desbloquea por sí sola el entrenamiento: falta aprobar el dominio, las etiquetas y la estrategia de validación.

## Decisión territorial pendiente

La intersección de las máscaras existentes constituye solo un **candidato** de soporte común, no una delimitación científica definitiva. Alternativas para el equipo:

1. Dominio de los corredores (≈802 km²) para comparación metodológica sobre idéntica extensión, con advertencia sobre pérdida de territorio del RF fino.
2. Dominio ampliado de la tesis fina (≈1551 km²) para reconstruir el problema original, con evaluación de corredores limitada a su soporte observado.
3. Polígono de estudio aprobado y reproducible, con justificación arqueológica, máscara y reglas de inclusión de celdas publicadas.

**No se selecciona automáticamente ninguna opción.** Una decisión debe registrar el polígono/CRS/fecha/fuente, la resolución, el criterio de celda y la unidad de observación; después se regenerarán etiquetas en ambos tamaños y las mismas particiones espaciales para comparaciones legítimas.

## Próximo hito de investigación

Completar la evidencia documental fila por fila, revisar si varios puntos representan el mismo sitio, comprobar los cuatro registros fuera de la máscara fina y decidir el dominio. **Ningún modelo se ha entrenado en esta etapa.**
