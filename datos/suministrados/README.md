# Catálogo de datos suministrados

Esta carpeta reúne los tres instancias JSON de entrada de **G2** utilizados por los ejecutores, la interfaz y las pruebas automatizadas del proyecto.

Los archivos contienen datos de entrada; los resultados se calculan al ejecutar los algoritmos y no están precargados.

## Archivos

| Archivo | Variante | Descripción |
|---|---|---|
| `costos_participacion.json` | G2-V1 | Cobertura máxima con costos de participación distintos y presupuesto global `presupuesto_participacion_W`. |
| `rondas_con_fallas.json` | G2-V2 | Asignación en varias rondas, con fallas fijadas, capacidad acumulada por nodo y presupuesto global compartido. |
| `interacciones_grafo.json` | G2-V3 | Dos escenarios sobre un mismo grafo no dirigido: modelo aditivo y modelo de competencia. |

## Descripción de los casos

### G2-V1 — Costos de participación
La cobertura de un conjunto de nodos es la cardinalidad de la unión de sus listas `cubre`. Cada nodo tiene un costo de participación y la selección debe respetar el presupuesto global.

### G2-V2 — Rondas con fallas
Las fallas están definidas en `fallas.por_ronda`; no se generan aleatoriamente. El presupuesto no gastado en una ronda puede utilizarse en las siguientes. La capacidad `presupuesto_total_nodo` limita la asignación acumulada de cada nodo.

### G2-V3 — Interacciones en grafo
El archivo contiene los escenarios `aditivo` y `competencia` sobre los mismos nodos y aristas. El escenario aditivo incluye el vector `h`; ambos escenarios conservan sus propios parámetros y tablas de utilidad.

## Ejecución

Desde la raíz del repositorio:

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/costos_participacion.json
python -m algoritmos.ejecutor_casos datos/suministrados/rondas_con_fallas.json
python -m algoritmos.ejecutor_casos datos/suministrados/interacciones_grafo.json
```

También se pueden ejecutar las variantes directamente con sus módulos o seleccionarlas desde la interfaz Streamlit.


### G2-V3 vecinal — influencia ponderada

`influencia_vecinal.json` define un modelo adicional con coeficiente positivo y capacidad por nodo, aristas ponderadas y parámetros de presupuesto e intensidad alpha. No sustituye los escenarios aditivo y competencia. Su formulación se documenta en [modelo_influencia_vecinal.md](../../documentacion/modelo_influencia_vecinal.md).

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/influencia_vecinal.json
```


## Banco sintético ampliado

El directorio `datos/sinteticos/vecinales/` contiene nueve instancias versionadas:
- 8, 16 y 32 nodos.
- Parámetros de densidad objetivo 0.05, 0.20 y 0.50.
- Semillas registradas en `metadatos_datos`.
- Capacidades, coeficientes y pesos generados de forma determinista.

Estos archivos son **datos sintéticos**, no redes reales. Se pueden regenerar o ampliar con:

```bash
python -m experimentos.generar_datos_vecinales
```

La generación por defecto crea 12 tamaños/densidades parametrizables en el script; cada archivo conserva semilla y parámetros de generación para trazabilidad.

## Extensión experimental multirronda

El contrato `variante_3_vecinal_multirronda` es una extensión experimental separada. Requiere `parametros.rondas`, `presupuesto_por_ronda`, y opcionalmente `alpha`, `probabilidad_falla`, `semilla`, además de `nodos` y `grafo`. Cada nodo declara `id`, `coeficiente` y `capacidad`. La simulación consume capacidades de forma acumulada y fija los fallos mediante semilla reproducible. No sustituye el contrato de G2-V2.


## Modelo tabulado de influencia vecinal

Los ejemplos `tabla_aditivo_demo.json` y `tabla_competencia_demo.json` usan el contrato independiente `variante_3_vecinal_tabla`. Cada nodo tiene una tabla de utilidad y una capacidad. El escenario aditivo requiere además `tabla_h`; el de competencia usa `gamma` para reducir entradas efectivas por las asignaciones de vecinos. Se usa interpolación lineal entre puntos y saturación después del último valor.

**Importante:** son las hipótesis tabuladas documentadas en el proyecto de referencia y no deben atribuirse como fórmula oficial del curso sin confirmación del docente. Ejecución:

```bash
python -m algoritmos.ejecutor_casos datos/sinteticos/vecinales/tabla_aditivo_demo.json
python -m algoritmos.ejecutor_casos datos/sinteticos/vecinales/tabla_competencia_demo.json
```


## Ejecución por lotes

```bash
python -m algoritmos.lote_casos datos/suministrados --output-dir resultados/lote_suministrados
```

Se recorren los archivos JSON de forma determinista, se aíslan los errores por archivo y se generan un resumen CSV y un informe JSON. Los datos sintéticos se mantienen en `datos/sinteticos/` y no deben confundirse con estas instancias.
