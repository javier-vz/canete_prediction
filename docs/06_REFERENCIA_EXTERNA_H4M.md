# Etapa 2 — Referencia externa H4m y criterios de comparabilidad

**Referencia fijada (lectura 26/11/2026):** [canete-corridor-model-h4m](https://github.com/javier-vz/canete-corridor-model-h4m), commit `a4759fe409f176c2a5ee28e1a1a874c09de3c448` (19/11/2026). Se cita esta versión exacta para evitar mezclar resultados de versiones anteriores.

## Qué datos son aprovechables

- **Máscara de 250 m:** `data/grilla_con_W_hidrica_publica.csv` contiene 12 826 centros de celda (801,625 km² nominales), con diez columnas ambientales y **sin las tres columnas arqueológicas restringidas**. Puede compararse con la nueva grilla de 250 m por igualdad de coordenadas; el número de filas coincidente por sí solo **no acredita** igualdad de máscara.
- **DEM:** `data/DEM_vallebajo.tif` (SRTM, ~30,96 m, EPSG:32718). La altitud proviene del píxel del DEM que contiene el centro; la pendiente histórica usa diferencias centrales después de imputación de NoData con la media. **La Etapa 1 usa una derivada de pendiente más conservadora, sin imputación de bordes.** Es necesario registrar esta diferencia, no sustituir silenciosamente una versión por otra.
- **Hidrografía:** `data/HydroRIVERS_canete_UTM18S.gpkg`; `dist_river_m` es distancia vectorial exacta al trazado de HydroRIVERS según el procedimiento documentado. La grilla reconstruida en `canete_prediction` utiliza distancias **aproximadas** por rasterización del DEM para sus vectores históricos. Las dos variables no representan exactamente la misma medición ni necesariamente la misma red; las acequias son una capa independiente.
- **Resultados de H4m:** el campo de tráfico **F** es el resultado principal de conectividad potencial; **L** es un campo compuesto secundario, no una probabilidad calibrada de presencia arqueológica. La configuración congelada contiene 25 atractores y 90 pares, sobre 12 826 celdas. Los resultados guardados se pueden examinar sin repetir simulaciones.
- **Proveniencia arqueológica H4m:** 84 **celdas** etiquetadas a aproximadamente 150 m de al menos 57 **registros** distintos, procedentes de varias investigaciones y SIGDA. **Ni 84 es el número de sitios únicos, ni esos registros constituyen necesariamente el mismo inventario de 188 observaciones MINCUL–PAVC.** El fichero de etiquetas/ubicaciones está restringido y no debe importarse a este proyecto sin revisión expresa.

## Evidencia cuantitativa que orienta el nuevo artículo

La tabla [H4m `tabla10_predictores.csv`](https://github.com/javier-vz/canete-corridor-model-h4m/blob/a4759fe409f176c2a5ee28e1a1a874c09de3c448/out/final/eval/tabla10_predictores.csv) presenta, **sobre el conjunto de evaluación propio de H4m**, AUC de 0,8496 para `1-h` (baja altitud), 0,8177 para `T`, 0,8089 para `E'`, 0,6129 para `F` y 0,8292 para `L`. **No son AUC transferibles** al Random Forest, cuya máscara, etiquetas y población de observaciones difieren. Estos resultados motivan líneas base ambientales y pruebas de valor añadido de la complejidad, sin afirmar ventaja o desventaja antes de una evaluación común.

## Herramienta nueva: auditoría ambiental y de máscara, no comparación de modelos

Descargar la **grilla ambiental pública** del commit fijado:

`https://github.com/javier-vz/canete-corridor-model-h4m/raw/a4759fe409f176c2a5ee28e1a1a874c09de3c448/data/grilla_con_W_hidrica_publica.csv`

Guardarla en `data/private/reference/h4m/grilla_con_W_hidrica_publica.csv` y ejecutar, después de las etapas 00–06:

```bat
python scripts\08_auditar_referencia_h4m.py
```

También puede indicarse la ruta manualmente con `--h4m-grid RUTA`. El script comprueba 12 826 filas, unicidad de coordenadas, coincidencia por `X,Y` con el dominio de 250 m de esta investigación y diferencias agregadas en altitud, pendiente y distancia fluvial. **Rechaza** un fichero que contenga `presencia_sitio_nuevo`, `distancia_sitios_nuevos` o `distancia_mincul`, para evitar introducir el inventario arqueológico restringido de H4m o sus etiquetas en la reconstrucción RF.

El resultado se escribe en `reports/private/08_h4m_mascara_y_ambiente_REFERENCIA.json`. **No habilita entrenamiento ni comparación predictiva.** Solo constata compatibilidad geométrica y diferencias entre variables ambientales; la selección de inventario, dominio, validación y protocolo estadístico sigue pendiente.

## Implicación para el protocolo JCAA

El nuevo artículo debe responder a una pregunta distinta: ¿cuánto aportan los predictores ambientales, los métodos supervisados y la evidencia de campo cuando se controla explícitamente la procedencia y el esfuerzo de registro? Si se añade H4m, la comparación será **secundaria**, sobre una misma máscara, los mismos positivos y una definición común de fondo/no etiquetado, sin tratar los resultados históricos de H4m como una evaluación RF. No se modificará el código congelado del modelo de corredores.
