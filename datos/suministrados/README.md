# Catálogo de datos suministrados

Esta carpeta contiene cuatro instancias JSON de entrada preparadas para ejecutar y verificar los contratos principales del proyecto. Se mantienen separadas del banco sintético generado por los experimentos, ubicado en `datos/sinteticos/`.

Los JSON contienen entradas; los resultados se calculan durante la ejecución y no están precargados.

## Instancias disponibles

| Archivo | Contrato | Descripción |
|---|---|---|
| `costos_participacion.json` | G2-V1 · `variante_1` | Cobertura de elementos con costos de participación y presupuesto global. |
| `rondas_con_fallas.json` | G2-V2 · `variante_2` | Asignación por rondas, fallas fijadas, capacidades acumuladas y presupuesto compartido. |
| `interacciones_grafo.json` | G2-V3 · `variante_3` | Escenarios aditivo y competencia sobre un grafo no dirigido. |
| `control_competencia_dos_nodos.json` | G2-V3 · `control_g2_v3_competencia` | Control oficial de dos nodos; compara voraz, búsqueda local y referencia exacta. |
| `influencia_vecinal.json` | Influencia vecinal · `variante_3_vecinal` | Utilidad logarítmica ponderada, pesos de aristas, capacidades y parámetro alpha. |

## Descripción de los contratos

### G2-V1 — Cobertura con costos

La cobertura de una selección es la cardinalidad de la unión de los elementos cubiertos por sus nodos. Cada nodo tiene un costo de participación y la selección debe respetar el presupuesto global.

### G2-V2 — Rondas con fallas

Las fallas se especifican en `fallas.por_ronda`; no se generan aleatoriamente en esta instancia. El presupuesto no utilizado puede permanecer disponible para rondas posteriores. La capacidad `presupuesto_total_nodo` limita la asignación acumulada por nodo.

### G2-V3 — Interacciones en grafo

El archivo contiene los escenarios `aditivo` y `competencia`, con parámetros y tablas de utilidad propios. Las ecuaciones implementadas se identifican como hipótesis del equipo cuando la especificación externa no determina una fórmula completa.

### Influencia vecinal ponderada

El contrato `variante_3_vecinal` representa la influencia de vecinos mediante pesos de aristas y el parámetro `alpha`. La formulación y sus propiedades se describen en [modelo_influencia_vecinal.md](../../documentacion/modelo_influencia_vecinal.md).

## Ejecución individual

Ejecuta los cuatro casos desde la raíz del repositorio:

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/costos_participacion.json
python -m algoritmos.ejecutor_casos datos/suministrados/rondas_con_fallas.json
python -m algoritmos.ejecutor_casos datos/suministrados/interacciones_grafo.json
python -m algoritmos.ejecutor_casos datos/suministrados/control_competencia_dos_nodos.json
python -m algoritmos.ejecutor_casos datos/suministrados/influencia_vecinal.json
```

También puedes ejecutar una instancia externa sin copiarla a esta carpeta:

```bash
python -m algoritmos.ejecutor_casos ruta/a/instancia.json
```

## Ejecución por lotes

```bash
python -m algoritmos.lote_casos datos/suministrados --output-dir resultados/lote_suministrados
```

El ejecutor recorre los JSON de forma recursiva y determinista, aísla los errores por archivo y genera `resumen_lote.csv` e `informe_lote.json`. Consulta el [manual técnico](../../documentacion/manual_tecnico.md) para las opciones disponibles y la interpretación de las métricas.

## Banco sintético vecinal

El directorio `datos/sinteticos/vecinales/` contiene instancias reproducibles de 8, 16 y 32 nodos, con densidades objetivo 0.05, 0.20 y 0.50. Los metadatos conservan semillas y parámetros de generación. Estos casos son sintéticos y no representan redes reales.

Para regenerarlos:

```bash
python -m experimentos.generar_datos_vecinales
```

## Otros contratos experimentales

Los archivos `tabla_aditivo_demo.json` y `tabla_competencia_demo.json` usan el contrato independiente `variante_3_vecinal_tabla`. El modelo aditivo requiere `tabla_h`; el modelo de competencia utiliza `gamma`. La interpolación de tablas es lineal y el valor se mantiene constante después del último punto.

El archivo `multirronda_demo.json` ilustra `variante_3_vecinal_multirronda`, una extensión experimental con fallas reproducibles y capacidades acumuladas. No reemplaza el contrato G2-V2.

Ejecutar los ejemplos tabulados:

```bash
python -m algoritmos.ejecutor_casos datos/sinteticos/vecinales/tabla_aditivo_demo.json
python -m algoritmos.ejecutor_casos datos/sinteticos/vecinales/tabla_competencia_demo.json
python -m algoritmos.ejecutor_casos datos/sinteticos/vecinales/multirronda_demo.json
```

No intercambies estructuras JSON entre contratos. Para conocer los campos admitidos, consulta el ejecutor, el validador y la documentación del modelo correspondiente.
