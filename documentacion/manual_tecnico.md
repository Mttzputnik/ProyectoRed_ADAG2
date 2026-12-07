# Manual técnico

## 1. Descripción

El proyecto implementa algoritmos de selección de nodos y asignación de presupuesto discreto, junto con variantes de cobertura con costos, simulación por rondas con fallas e interacciones sobre grafos. El núcleo está en Python; la interfaz de exploración usa Streamlit.

## 2. Arquitectura

La organización separa responsabilidades:

| Carpeta | Responsabilidad |
|---|---|
| `algoritmos/` | Algoritmos, configuración central, modelos, generación de instancias, simulación y verificación. |
| `datos/suministrados/` | Casos JSON de entrada para G2-V1, G2-V2 y G2-V3. |
| `experimentos/` | Benchmarks y medición de rendimiento. |
| `interfaz/` | Aplicación web local en Streamlit. |
| `pruebas/` | Pruebas automatizadas con `unittest` y `pytest`. |
| `resultados/` | CSV y gráficas generadas por los experimentos. |
| `documentacion/` | Análisis teórico, manual y supuestos del modelo de interacción. |

Los diagramas detallados de arquitectura, auditoría y modelos se encuentran en [diagramas.md](diagramas.md). La interfaz separa la carga de entradas, las vistas por variante y los componentes gráficos.
## 3. Requisitos e instalación

- Python 3.10–3.13, versiones verificadas por CI. Versiones posteriores no están certificadas.
- Dependencias declaradas en `requirements.txt`: Matplotlib, NetworkX y Streamlit.
- Git para clonar el repositorio.

```bash
git clone https://github.com/Mttzputnik/ProyectoRed_ADAG2.git
cd ProyectoRed_ADAG2
python -m venv .venv
```

Activar el entorno:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# Linux / macOS
source .venv/bin/activate
```

Instalar:

```bash
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

## 4. Ejecución

### 4.1 Demostración

```bash
python demostracion.py
```

Ejecuta un ejemplo integrado de selección, asignación y simulación e imprime trazas y comparaciones disponibles.

### 4.2 Ejecutor unificado G2

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/costos_participacion.json
python -m algoritmos.ejecutor_casos datos/suministrados/rondas_con_fallas.json
python -m algoritmos.ejecutor_casos datos/suministrados/interacciones_grafo.json
python -m algoritmos.ejecutor_casos datos/suministrados/control_competencia_dos_nodos.json
```

El campo raíz `caso` identifica `variante_1`, `variante_2`, `variante_3`, `control_g2_v3_competencia`, `variante_3_vecinal` o la extensión experimental `variante_3_vecinal_multirronda`. El control oficial V3 se carga desde su JSON, compara voraz, búsqueda local y óptimo exacto, y adjunta un bloque `verificacion` con comprobaciones independientes.

Cada ejecución genera automáticamente una carpeta única en `resultados/ejecuciones/` con el JSON original (`entrada.json`), informe, resultados, trazas, verificaciones y metadatos. Los metadatos incluyen parámetros efectivos, algoritmo, tiempo medido, versión de Python, plataforma y configuración aplicada. Se actualiza además `resultados/resumen.csv`. Para guardar además una copia en una ruta explícita:

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/costos_participacion.json --output resultados/mi_resultado.json
```

Opciones adicionales: `--no-evidence` desactiva la generación automática, `--evidence-dir ruta/alternativa` cambia el directorio raíz y `--model-config ruta/config.json` carga sobreescrituras validadas de la configuración central.

Opciones disponibles:

| Opción | Uso |
|---|---|
| `--exact-max-nodes` | Máximo de nodos para la referencia exacta de V1 (predeterminado: 18). |
| `--max-seed-combinations` | Límite de semillas triples que examina el algoritmo B de V1. |
| `--max-states` | Máximo de estados de la búsqueda exacta de V2 (predeterminado: 1 000 000). |
| `--max-transitions` | Máximo de transiciones de V2 (predeterminado: 10 000 000). |
| `--exact-max-states` | Máximo de estados de referencia exacta de V3 (predeterminado: 250 000). |
| `--output` | Archivo JSON donde guardar el informe. |

Los límites evitan búsquedas exactas de tamaño excesivo. Si se supera uno, la ejecución informa el error en vez de etiquetar una búsqueda incompleta como óptima.

### 4.3 Ejecución masiva de JSON

El módulo `algoritmos/lote_casos.py` permite ejecutar una carpeta completa de instancias, de forma recursiva por defecto:

```bash
python -m algoritmos.lote_casos datos/suministrados --output-dir resultados/lote_suministrados
```

Opciones: `--flat` limita la búsqueda al directorio raíz, `--max-file-mb` limita el tamaño de cada archivo y `--no-evidence` desactiva los expedientes individuales. El proceso continúa si un JSON no se puede leer o no cumple su contrato. Genera `resumen_lote.csv` e `informe_lote.json`.

Para cada caso válido registra duración, tamaño de entrada, llamadas de funciones Python y memoria pico medida con `tracemalloc`. Las llamadas de funciones son un proxy de perfilado del intérprete, no un conteo exacto de operaciones aritméticas o comparaciones del algoritmo. El perfilado añade sobrecarga; para comparar tiempos publicados deben usarse los benchmarks sin perfilado y repetir las mediciones en el mismo entorno.

### 4.4 Reglas individuales de sustentación G2

El módulo `algoritmos/reglas_sustentacion.py` implementa las tres reglas individuales para V2 y V3 sin sustituir los solucionadores originales.

- V2, regla 1: parte del calendario voraz y realiza intercambios de participantes que no fallaron; cada intercambio se conserva únicamente si aumenta la utilidad total recalculada.
- V2, regla 2: ejecuta los planes uniforme y concentrado al inicio con idéntica semilla, y devuelve el de mayor utilidad acumulada.
- V2, regla 3: divide los nodos en dos grupos, filtra las fallas por grupo y ejecuta cada grupo con `floor(B/2)`; devuelve el grupo de mayor utilidad.
- V3, regla 1: explora transferencias de exactamente una unidad entre nodos adyacentes y acepta solo mejoras estrictas.
- V3, regla 2: búsqueda beam de anchura dos; en cada nivel conserva las dos mejores asignaciones factibles.
- V3, regla 3: induce dos subgrafos por mitades de nodos, ejecuta el voraz con el presupuesto B en cada mitad y devuelve la mejor solución embebida en el orden original.

Ejemplos:
```bash
python -m algoritmos.reglas_sustentacion datos/suministrados/rondas_con_fallas.json --variant 2 --rule 1 --seed 2026
python -m algoritmos.reglas_sustentacion datos/suministrados/rondas_con_fallas.json --variant 2 --rule 2 --seed 2026
python -m algoritmos.reglas_sustentacion datos/suministrados/rondas_con_fallas.json --variant 2 --rule 3 --seed 2026
python -m algoritmos.reglas_sustentacion datos/suministrados/control_competencia_dos_nodos.json --variant 3 --rule 1
python -m algoritmos.reglas_sustentacion datos/suministrados/control_competencia_dos_nodos.json --variant 3 --rule 2
python -m algoritmos.reglas_sustentacion datos/suministrados/control_competencia_dos_nodos.json --variant 3 --rule 3
```

La aplicación Streamlit ofrece estos controles en el expander **Sustentación individual — reglas G2**. La regla 1 de V3 es una búsqueda local de una unidad y no sustituye la heurística de transferencia de bloques usada en el control oficial 7→9.

### 4.5 Interfaz web

```bash
streamlit run interfaz/aplicacion.py
```

Streamlit inicia un servidor local y muestra la dirección en la terminal. La coordinación está en `interfaz/aplicacion.py`; `interfaz/componentes/` contiene carga y gráficas, y `interfaz/paginas/` contiene las vistas de V1, V2 y V3. La interfaz incluye el control oficial de competencia V3, guarda evidencias al ejecutar y permite descargarlas como ZIP.

Para generar los expedientes deterministas de sustentación de V1, V2 y V3:

```bash
python -m experimentos.generar_evidencias_controles
```

El generador guarda cada entrada, resultado, verificación, traza y metadatos en `resultados/controles_g2/`. Usa la semilla 2026 para las políticas de V2 y conserva las fallas realizadas en cada entrada para facilitar su reproducción.

## 5. Datos de entrada

Los archivos suministrados están en `datos/suministrados/`:

| Archivo | Variante | Contenido |
|---|---|---|
| `costos_participacion.json` | G2-V1 | Cobertura de elementos con costos de participación y presupuesto global. |
| `rondas_con_fallas.json` | G2-V2 | Rondas, fallas fijadas, capacidades acumuladas y presupuesto compartido. |
| `interacciones_grafo.json` | G2-V3 | Escenarios aditivo y competencia sobre un grafo no dirigido. |
| `influencia_vecinal.json` | G2-V3 adicional | Influencia ponderada sobre grafo con presupuesto y capacidades. |
| `datos/sinteticos/vecinales/tabla_*_demo.json` | V3 tabulada | Subcasos aditivo y competencia con utilidades tabuladas. |
| `datos/sinteticos/vecinales/` | Banco experimental | Nueve instancias reproducibles con 8, 16 y 32 nodos y tres densidades. |

Las estructuras específicas y la interpretación de estos casos se describen en [datos/suministrados/README.md](../datos/suministrados/README.md). No se deben intercambiar los contratos de las variantes: cada una tiene campos y reglas de validación propios.

## 6. Componentes principales

| Módulo | Responsabilidad |
|---|---|
| `asignacion_presupuesto.py` | Reparto discreto por max-heap y referencia exacta. |
| `seleccion_cobertura.py` | Maximum Coverage voraz, exacto y cobertura con costos. |
| `variantes_cobertura_costos.py` | Algoritmos A y B para G2-V1. |
| `cobertura_con_costos.py` | Adaptador y validador de G2-V1. |
| `optimizacion_rondas_fallas.py` | Optimización exacta conjunta de G2-V2. |
| `heuristica_secuencial_rondas.py` | Estrategia secuencial comparativa de G2-V2. |
| `optimizacion_interacciones_grafo.py` | Modelos de interacción y referencia exacta de G2-V3. |
| `asignacion_influencia_vecinal.py` | API independiente de asignación con influencia vecinal. |
| `cotas_continuas_vecinales.py` | Relajación continua Frank-Wolfe y cota superior por tangentes. |
| `vecinos_tabla.py` | Modelo tabulado aditivo/competencia, con greedy y exacto acotado. |
| `simulacion_vecinal_multirronda.py` | Extensión experimental con fallas reproducibles y capacidades acumuladas. |
| `simulacion_multirronda.py` | Simulación con fallas y efectos entre rondas. |
| `verificacion_independiente.py` | Revisión independiente de restricciones y objetivos de G2. |
| `ejecutor_casos.py` | Punto de entrada unificado para archivos JSON. |
| `lote_casos.py` | Ejecución masiva, perfilado y resumen de múltiples JSON. |

## 7. Pruebas

Ejecutar desde la raíz:

```bash
python -m unittest discover -s pruebas -v
python -m pytest -q
```

La suite incluye pruebas de asignación discreta, Maximum Coverage, variantes G2, influencia vecinal, relajación continua, simulación multirronda, generación reproducible de datos, validación de entradas y verificación independiente. El conteo de pruebas puede cambiar conforme se amplíe el proyecto; por eso este manual no fija una cifra que pueda quedar desactualizada.

Para ejecutar una prueba específica:

```bash
python -m unittest pruebas.test_interacciones_grafo -v
```

## 8. Experimentos

### Benchmark de complejidad

```bash
python experimentos/benchmark_complejidad.py
```

Mide asignación con heap y Maximum Coverage voraz en cinco tamaños de entrada. Guarda el CSV `resultados/tiempos_benchmark.csv` y, si Matplotlib está instalado, las gráficas `tiempo_asignacion_heap.png` y `tiempo_cobertura_maxima_voraz.png`.

### Benchmark G2-V1

```bash
python -m experimentos.benchmark_cobertura_costos --repetitions 5 --seed 2026
```

Compara voraz por razón, algoritmos A/B y referencia exacta en instancias sintéticas. Guarda `resultados/benchmark_cobertura_costos.csv`.

### Campaña ampliada de complejidad G2-V2 y G2-V3

```bash
python -m experimentos.benchmark_complejidad_v2_v3 --repetitions 3 --seed 2026
```

Varía nodos, rondas y proporción de fallas en V2; y nodos, densidad de aristas y fracción de presupuesto en V3. Registra tiempos medianos, proxies del espacio de búsqueda y calidad frente a la referencia exacta cuando está disponible. Exporta `resultados/benchmark_complejidad_v2_v3.csv`. La interpretación de los proxies y los límites estadísticos se explica en [analisis_experimental.md](analisis_experimental.md).

### Benchmark base G2-V2 y G2-V3

```bash
python -m experimentos.benchmark_v2_v3 --repetitions 3 --seed 2026
```

Genera instancias sintéticas reproducibles de tamaños 4, 6 y 8. En V2 compara la heurística secuencial con la optimización exacta conjunta. En V3 mide por separado el voraz marginal y la referencia exacta para los escenarios aditivo y competencia. Si el número de estados excede el umbral, el CSV marca `exact_available=false` y no calcula una razón respecto a un óptimo no disponible. El resultado se guarda en `resultados/benchmark_v2_v3.csv`.

### Campaña ampliada de influencia vecinal

```bash
python -m experimentos.benchmark_vecinal_ampliado --repetitions 3 --seed 2026
python -m experimentos.generar_datos_vecinales
```

El benchmark mide escalabilidad por tamaño/densidad, lazy greedy y relajación continua Frank-Wolfe. Registra reevaluaciones, gap dual, cotas, calidad frente al óptimo exacto cuando es viable y ajustes de regresión descriptivos. Produce `benchmark_vecinal_ampliado.csv` y `benchmark_vecinal_regresion.json`. Los datos generados son sintéticos, no observaciones de una red real.

## 9. Resultados y verificación

El ejecutor produce un informe JSON y un expediente automático con `entrada.json`, `informe.json`, `resultado.json`, `resultado.csv`, `trazas.json`, `trazas.csv`, `verificacion.json`, `verificacion.csv` y `metadatos.json`. También consolida las ejecuciones en `resultados/resumen.csv`.

- `archivo_entrada` y `directorio_evidencias` se guardan como rutas relativas al repositorio cuando el recurso está dentro de él; así el resumen no depende de la ubicación local.
- `utilidad_voraz`, `utilidad_mejorada` y `utilidad_exacta` se informan por separado cuando están disponibles.
- `utilidad_total` conserva la utilidad principal del resultado; si no existe un valor principal, prioriza exacto, mejorado y voraz. `fuente_utilidad_total` identifica el origen registrado. En el control V3, por tanto, el total corresponde a la referencia exacta (9), no al greedy (7).

- `caso`: variante detectada.
- `resultado`: salida del algoritmo con selección, asignación, utilidad y trazas que correspondan.
- `verificacion`: comprobaciones calculadas de nuevo a partir de la entrada.
- `heuristica_secuencial`: comparación adicional para G2-V2.

La verificación comprueba factibilidad y consistencia según las reglas codificadas. No prueba que toda solución heurística sea óptima ni añade garantías de aproximación.

La interfaz tiene navegación entre «Ejecutar caso», «Lote de JSON» e «Historial y experimentos». Permite cargar varios archivos, revisar estados, descargar el resumen CSV, filtrar ejecuciones por variante, inspeccionar entradas e informes y consultar benchmarks.

Consulta [diagramas.md](diagramas.md) para los diagramas de arquitectura, flujo de ejecución y modelos.

## 10. Limitaciones y supuestos

- Las referencias exactas tienen crecimiento combinatorio y están limitadas a instancias pequeñas.
- Los benchmarks usan datos sintéticos y sus tiempos dependen del entorno.
- La interpretación de presupuesto acumulado y fallas de G2-V2 es la implementada en el código y los casos JSON; debe contrastarse con cualquier especificación externa adicional.
- Las ecuaciones de interacción aditiva y competencia en G2-V3 son supuestos de modelado del equipo, ya que los archivos de referencia no especifican las fórmulas. Consultar [modelo_interacciones_grafo.md](modelo_interacciones_grafo.md).
- La garantía (1-1/e) se aplica a Maximum Coverage monótono submodular con restricción de cardinalidad y, bajo sus hipótesis específicas, al modelo vecinal logarítmico con presupuesto uniforme. No se traslada automáticamente a modelos con costos arbitrarios ni al escenario de competencia. La extensión vecinal multirronda es experimental y separada de G2-V2.

## Ejecución masiva y métricas

```bash
python -m algoritmos.lote_casos datos/suministrados --output-dir resultados/lote_suministrados
```

La búsqueda es recursiva por defecto; `--flat` limita el análisis al directorio raíz, `--max-file-mb` limita el tamaño de cada JSON y `--no-evidence` desactiva expedientes individuales. Se producen `resumen_lote.csv` e `informe_lote.json`. El lote continúa ante archivos inválidos y devuelve un código de salida no exitoso si hubo errores o verificaciones fallidas.

Por instancia se registra tamaño en bytes, duración, llamadas de funciones Python y memoria pico de `tracemalloc`. Las llamadas Python son proxies de perfilado, no conteos de operaciones matemáticas; el perfilado introduce sobrecarga y no debe compararse con tiempos de benchmarks limpios.

## Validación

```bash
python -m compileall -q algoritmos pruebas interfaz experimentos
python -m unittest discover -s pruebas -v
python -m pytest -q
```

Una verificación válida acredita las restricciones comprobadas por el verificador, no la optimalidad. La optimalidad solo se afirma cuando la referencia exacta completa su búsqueda.


## Validación específica de G2

Las pruebas de V1, V2 y V3 están integradas en los módulos de pruebas generales:

```bash
python -m unittest pruebas.test_variantes_cobertura_costos -v
python -m unittest pruebas.test_optimizacion_rondas_fallas -v
python -m unittest pruebas.test_interacciones_grafo -v
```

Para repetir las campañas de medición:

```bash
python -m experimentos.benchmark_cobertura_costos --repetitions 5 --seed 2026
python -m experimentos.benchmark_segunda_entrega --repetitions 5 --seed 2026
python -m experimentos.generar_evidencias_controles
python -m experimentos.generar_informe_g2
```

El informe consolidado se genera en `documentacion/informe_segunda_entrega_g2.md`, a partir de los dos CSV de campaña. Los expedientes y mediciones se publican además como artefacto de CI `entrega-g2`. La ejecución de casos G2 se realiza desde `algoritmos.ejecutor_casos` o desde la opción «Ejecutar caso» de Streamlit. No hay un ejecutor conjunto ni una página separada de controles G2.
