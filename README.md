# Proyecto Red — Análisis y Diseño de Algoritmos

Implementación de algoritmos para **seleccionar nodos**, **asignar presupuestos discretos** y estudiar su comportamiento en escenarios de cobertura, costos, fallas e interacciones en grafos. Incluye referencias exactas para instancias pequeñas, verificación independiente, experimentos reproducibles e interfaz web.

Proyecto académico de Análisis y Diseño de Algoritmos, Universidad de Caldas.

## Contenido

- [Problema y alcance](#problema-y-alcance)
- [Algoritmos](#algoritmos)
- [Instalación](#instalación)
- [Ejecución](#ejecución)
- [Interfaz](#interfaz)
- [Pruebas y experimentos](#pruebas-y-experimentos)
- [Evidencias](#evidencias)
- [Configuración del modelo](#configuración-del-modelo)
- [Estructura](#estructura)
- [Documentación](#documentación)
- [Consideraciones](#consideraciones)

## Problema y alcance

El proyecto aborda dos decisiones principales:

1. **Selección:** elegir nodos para maximizar la cantidad de elementos cubiertos.
2. **Asignación:** distribuir unidades enteras de presupuesto entre nodos, maximizando la utilidad total.

También se estudian variantes con costos de participación, fallas por ronda e interacciones entre vecinos de un grafo. Los datos incluidos son casos de prueba y escenarios sintéticos; no representan mediciones de una red real.

## Algoritmos

| Componente | Descripción |
|---|---|
| Asignación discreta | Voraz con max-heap para marginales no crecientes y referencia exacta para instancias pequeñas. |
| Maximum Coverage | Selección voraz por ganancia marginal y solución exacta por enumeración. |
| G2-V1: costos | Cobertura con presupuesto de participación; incluye voraz por razón, algoritmos A/B y referencia exacta. |
| G2-V2: fallas | Optimización conjunta por rondas y estrategia heurística secuencial. |
| G2-V3: interacciones | Modelos aditivo y de competencia sobre un grafo. |
| G2-V3 vecinal | Influencia vecinal ponderada, lazy greedy, búsqueda local, relajación continua Frank-Wolfe, cotas superiores tangentes, referencia exacta opcional y verificación independiente. |
| V3 vecinal tabulada | Subcasos aditivo y competencia con interpolación de tablas, greedy y exacto para instancias pequeñas. |
| V3 vecinal multirronda experimental | Simulación por rondas con fallas reproducibles, capacidades acumuladas y optimización sobre el subgrafo activo. |
| Verificación | Recalcula restricciones y objetivos desde la entrada para revisar la factibilidad de los resultados. |
| Simulación | Ejecuta rondas con fallas reproducibles y efectos de vecindad. |

La garantía clásica de aproximación (1-1/e) corresponde a Maximum Coverage monótono submodular con restricción de cardinalidad y, bajo sus hipótesis, al modelo vecinal logarítmico. Los modelos tabulados aditivo/competencia se documentan como supuestos independientes; no se extienden automáticamente las garantías entre contratos.

## Instalación

**Requisitos:** Python 3.10 o superior. Matplotlib se usa para generar gráficas y Streamlit para la interfaz.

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

Instalar dependencias:

```bash
python -m pip install -r requirements.txt

# Dependencias de desarrollo y pruebas (incluye pytest)
python -m pip install -r requirements-dev.txt
```

## Ejecución

Todos los comandos se ejecutan desde la raíz del proyecto.

**Demostración general**

```bash
python demostracion.py
```

**Ejecutor unificado de los casos G2**

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/costos_participacion.json
python -m algoritmos.ejecutor_casos datos/suministrados/rondas_con_fallas.json
python -m algoritmos.ejecutor_casos datos/suministrados/interacciones_grafo.json
python -m algoritmos.ejecutor_casos datos/suministrados/influencia_vecinal.json
```

Guardar el resultado en un archivo:

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/costos_participacion.json --output resultados/mi_resultado.json
```

El ejecutor identifica la variante desde el campo `caso`, ejecuta el algoritmo correspondiente y agrega una verificación independiente. Los límites de búsqueda exacta se pueden ajustar mediante las opciones CLI descritas en el [manual técnico](documentacion/manual_tecnico.md).

## Interfaz

```bash
streamlit run interfaz/aplicacion.py
```

La aplicación permite cargar casos individuales o ejecutar varios JSON desde «Lote de JSON», consultar resultados, revisar visualizaciones y verificar cada caso. Los errores de un archivo no interrumpen el procesamiento de los demás.

## Pruebas y experimentos

**Ejecutar pruebas**

```bash
python -m unittest discover -s pruebas -v
python -m pytest -q
```

**Ejecución masiva y perfilado por caso**

```bash
python -m algoritmos.lote_casos carpeta/de/casos --output-dir resultados/sustentacion
```

El proceso continúa ante errores individuales y genera `resumen_lote.csv` e `informe_lote.json`. Para cada JSON válido registra tamaño de entrada, duración, llamadas de funciones Python y memoria pico con `tracemalloc`. Las llamadas Python son un proxy del perfilador, no un conteo exacto de operaciones matemáticas.

**Benchmark de complejidad**

```bash
python experimentos/benchmark_complejidad.py
```

**Benchmark de cobertura con costos**

```bash
python -m experimentos.benchmark_cobertura_costos --repetitions 5 --seed 2026

# Benchmarks de V2 y V3
python -m experimentos.benchmark_v2_v3 --repetitions 3 --seed 2026
```

Los resultados de benchmarks se almacenan en `resultados/`. La campaña ampliada de V2/V3 varía nodos, rondas, fallas, densidad y presupuesto. Ejecuta:

```bash
python -m experimentos.benchmark_complejidad_v2_v3 --repetitions 3 --seed 2026
python -m experimentos.benchmark_influencia_vecinal --repetitions 5 --seed 2026
python -m experimentos.benchmark_vecinal_ampliado --repetitions 3 --seed 2026
python -m experimentos.generar_datos_vecinales
```

Cada ejecución del ejecutor o de Streamlit genera un expediente en `resultados/ejecuciones/` y actualiza `resultados/resumen.csv`. Los tiempos dependen del equipo y de las condiciones de ejecución. Las mediciones sintéticas sirven para comparar implementaciones, pero no sustituyen una validación sobre datos reales o una instancia oficial.

## Evidencias

Cada ejecución genera una carpeta independiente con `entrada.json` (contenido original), `informe.json`, `resultado.json`/`resultado.csv`, `trazas.json`/`trazas.csv`, `verificacion.json`/`verificacion.csv` y `metadatos.json`. Los metadatos incluyen parámetros efectivos, algoritmo, duración, versión de Python, plataforma y configuración del modelo. El resumen global se consolida en `resultados/resumen.csv`. En CLI se puede desactivar con `--no-evidence` o cambiar el directorio con `--evidence-dir`.

## Configuración del modelo

Los límites y supuestos se centralizan en `algoritmos/configuracion_modelo.py`. Se pueden sobreescribir desde un JSON con `--model-config ruta/config.json`; las claves desconocidas y los límites inválidos se rechazan. Las ecuaciones de V3 se conservan explícitamente como hipótesis del equipo.

## Estructura

```text
ProyectoRed_ADAG2/
├── algoritmos/       # Implementaciones, configuración, modelos y verificadores
├── datos/            # Casos JSON de entrada
├── documentacion/    # Análisis teórico y manual técnico
├── experimentos/     # Benchmarks reproducibles
├── interfaz/         # Aplicación Streamlit modular (componentes y páginas)
├── pruebas/          # Pruebas automatizadas
├── resultados/       # Benchmarks, gráficas y evidencias por ejecución
├── demostracion.py   # Ejemplo de ejecución
└── requirements.txt  # Dependencias
```

## Documentación

| Documento | Contenido |
|---|---|
| [Análisis teórico](documentacion/analisis_teorico.md) | Modelo de asignación, Maximum Coverage, complejidad, submodularidad y NP-dureza. |
| [Manual técnico](documentacion/manual_tecnico.md) | Arquitectura, contratos, formatos de entrada/salida, comandos y límites operativos. |
| [Modelo de influencia vecinal](documentacion/modelo_influencia_vecinal.md) | Ecuaciones, hipótesis, propiedades DR-submodulares, relajación continua y cotas. |
| [Datos sintéticos](datos/suministrados/README.md) | Catálogo de casos administrados y banco reproducible de grafos vecinales sintéticos. |
| [Modelo G2-V3](documentacion/modelo_interacciones_grafo.md) | Ecuaciones, hipótesis y consecuencias de los escenarios de interacción. |
| [Datos suministrados](datos/suministrados/README.md) | Descripción de los casos JSON de prueba y cómo ejecutarlos. |
| [Diagramas](documentacion/diagramas.md) | Arquitectura, flujo de ejecución y modelos. |
| [Análisis experimental](documentacion/analisis_experimental.md) | Variables de experimentación, proxies de complejidad y límites de interpretación. |
| [Guía de sustentación](sustentacion/guia_estudio.md) | Modelos, garantías, complejidad y preguntas de práctica. |
| [Guía de ejecución en vivo](sustentacion/guia_cambios_en_vivo.md) | Procedimiento para ejecutar JSON nuevos durante la defensa. |

## Sustentación y ejecución en vivo

Se añadieron guías operativas específicas para practicar la explicación del modelo y ejecutar un JSON recibido durante la sustentación:

- [Guía de estudio y sustentación](sustentacion/guia_estudio.md)
- [Guía de cambios en vivo](sustentacion/guia_cambios_en_vivo.md)

El ejecutor acepta un archivo JSON externo mediante una ruta posicional:

```bash
python -m algoritmos.ejecutor_casos ruta/al/caso.json
```

La interfaz también admite cargar JSON desde el navegador:

```bash
streamlit run interfaz/aplicacion.py
```

## Consideraciones

- Las referencias exactas se utilizan para contrastar instancias pequeñas; su costo crece combinatoriamente.
- Los experimentos usan instancias sintéticas y semillas para facilitar su repetición.
- Las ecuaciones de interacción aditiva y competencia de G2-V3 son **supuestos de modelado del equipo** porque los archivos de referencia no especifican sus fórmulas. No deben presentarse como ecuaciones oficiales del docente.
- La verificación independiente comprueba factibilidad y consistencia; no convierte una heurística en una solución óptima ni demuestra garantías que no se hayan probado.

## Integrantes

| Integrante | Código |
|---|---:|
| Mateo Andrés Fracica Calderón | 11419 |
| Andrés Felipe Ríos Castaño | 31381 |


## Ejecución masiva

Procesa una carpeta completa de instancias JSON, de forma recursiva y en orden determinista:

```bash
python -m algoritmos.lote_casos datos/suministrados --output-dir resultados/lote_suministrados
```

El proceso continúa ante errores individuales y produce `resumen_lote.csv` e `informe_lote.json`. Las métricas de llamadas Python son proxies del perfilador, no conteos de operaciones matemáticas; el perfilado añade sobrecarga y sus tiempos no sustituyen los benchmarks dedicados.

## Calidad y reproducibilidad

```bash
python -m compileall -q algoritmos pruebas interfaz experimentos
python -m unittest discover -s pruebas -v
python -m pytest -q
```

Las instancias de `datos/suministrados/` se mantienen separadas del banco generado en `datos/sinteticos/`. Las garantías teóricas solo aplican bajo las hipótesis documentadas. Una verificación satisfactoria no implica automáticamente optimalidad.

Consulta el [índice de documentación](documentacion/README.md) para el recorrido técnico y académico.
