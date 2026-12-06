# Proyecto Red — Análisis y Diseño de Algoritmos

<p align="center">
  <img src="assets/banner-proyecto-red.svg" alt="Proyecto Red ADAG2: algoritmos, grafos y optimización" width="100%" />
</p>

<p align="center">
  <strong>Universidad de Caldas · Análisis y Diseño de Algoritmos II</strong><br />
  Selección de nodos · Asignación de presupuesto · Optimización sobre grafos
</p>

---

Proyecto académico de la Universidad de Caldas que implementa y compara algoritmos de selección de nodos, asignación de presupuesto discreto y optimización sobre grafos. Incluye variantes de cobertura con costos, fallas por rondas e interacciones, además de verificadores independientes, experimentos reproducibles, ejecución individual y masiva, evidencias e interfaz Streamlit.

## Contenido

- [Alcance y variantes](#alcance-y-variantes)
- [Arquitectura](#arquitectura)
- [Instalación](#instalación)
- [Ejecución individual](#ejecución-individual)
- [Ejecución por lotes](#ejecución-por-lotes)
- [Interfaz](#interfaz)
- [Pruebas](#pruebas)
- [Experimentos](#experimentos)
- [Evidencias y configuración](#evidencias-y-configuración)
- [Datos](#datos)
- [Documentación](#documentación)
- [Alcances y limitaciones](#alcances-y-limitaciones)

## Alcance y variantes

| Componente | Objetivo y métodos |
|---|---|
| Asignación discreta | Reparto de unidades con marginales no crecientes mediante max-heap y referencia exacta. |
| Maximum Coverage | Maximizar elementos cubiertos con greedy y enumeración exacta. |
| G2-V1 | Cobertura con costos de participación; voraz por razón, algoritmos A/B y referencia exacta acotada. |
| G2-V2 | Asignación conjunta por rondas con fallas; búsqueda exacta y heurística secuencial. |
| G2-V3 | Interacciones aditiva y de competencia sobre un grafo; voraz y referencia exacta acotada. |
| Influencia vecinal | Utilidad logarítmica ponderada; greedy, búsqueda local, exacto acotado y relajación continua. |
| Modelo vecinal tabulado | Subcasos aditivo y competencia con interpolación de tablas. |
| Extensión vecinal multirronda | Simulación experimental con fallas reproducibles y capacidades acumuladas. |

Cada variante tiene un contrato de entrada propio. Las garantías teóricas no se trasladan automáticamente entre modelos.

## Arquitectura

La solución está organizada por responsabilidades. El siguiente esquema muestra el recorrido desde la entrada hasta la generación de resultados y evidencias.

<p align="center">
  <img src="assets/arquitectura-proyecto.svg" alt="Diagrama de arquitectura por capas de Proyecto Red ADAG2" width="100%" />
</p>

| Capa | Componentes | Responsabilidad |
|---|---|---|
| Presentación | CLI y Streamlit | Recibir instancias JSON, configurar la ejecución y presentar resultados. |
| Orquestación | `ejecutor_casos.py`, `configuracion_modelo.py` | Identificar el contrato, aplicar límites y coordinar el solucionador. |
| Núcleo algorítmico | G2-V1, G2-V2, G2-V3 y extensiones vecinales | Resolver los modelos de cobertura, rondas, fallas e interacciones. |
| Verificación | `verificacion_independiente.py` | Recalcular objetivos y comprobar restricciones sin depender del solucionador. |
| Evidencias | `evidencias.py`, `resultados/` | Conservar entradas, informes, trazas, verificaciones y metadatos. |

**Estructura del repositorio**

- `algoritmos/`: solucionadores, validadores, verificadores, configuración y evidencias.
- `datos/suministrados/`: instancias de entrada preparadas para ejecutar.
- `datos/sinteticos/`: instancias generadas mediante scripts reproducibles.
- `experimentos/`: benchmarks y generadores de datos.
- `interfaz/`: aplicación Streamlit y páginas modulares.
- `pruebas/`: pruebas unitarias, de integración y regresión.
- `documentacion/`: análisis, modelos, diagramas y manual técnico.
- `sustentacion/`: guías de estudio y ejecución en vivo.
- `resultados/`: informes, CSV, gráficas y evidencias generadas.

Consulta [los diagramas técnicos](documentacion/diagramas.md) para ver el flujo de ejecución, los modelos comparados y el expediente de auditoría.

## Instalación

Requisitos: Python 3.10 o superior y Git.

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

Instalar dependencias de ejecución y desarrollo:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

## Ejecución individual

Todos los comandos se ejecutan desde la raíz del repositorio.

Demostración integrada:

```bash
python demostracion.py
```

Ejecutar instancias suministradas:

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/costos_participacion.json
python -m algoritmos.ejecutor_casos datos/suministrados/rondas_con_fallas.json
python -m algoritmos.ejecutor_casos datos/suministrados/interacciones_grafo.json
python -m algoritmos.ejecutor_casos datos/suministrados/influencia_vecinal.json
```

El ejecutor identifica el contrato desde el campo raíz `caso`, ejecuta el solucionador y adjunta la verificación independiente. También admite archivos externos:

```bash
python -m algoritmos.ejecutor_casos ruta/a/instancia.json
```

Para consultar opciones y límites:

```bash
python -m algoritmos.ejecutor_casos --help
```

Para guardar una copia del informe:

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/costos_participacion.json --output resultados/mi_informe.json
```

## Ejecución por lotes

Procesa todos los JSON de una carpeta, recursivamente por defecto:

```bash
python -m algoritmos.lote_casos datos/suministrados --output-dir resultados/lote_suministrados
```

Opciones disponibles: `--flat` (sin búsqueda recursiva), `--max-file-mb NUM` (tamaño máximo por archivo), `--no-evidence` (sin expedientes individuales) y `--output-dir RUTA`.

Se generan `resumen_lote.csv` e `informe_lote.json`. Los errores de un archivo no detienen el lote. Las métricas incluyen tamaño de entrada, duración, llamadas de funciones Python y memoria pico rastreada con `tracemalloc`. Las llamadas Python son un proxy del perfilador, no un conteo de operaciones matemáticas. La instrumentación añade sobrecarga; sus tiempos no deben compararse directamente con benchmarks sin perfilado.

## Interfaz

```bash
streamlit run interfaz/aplicacion.py
```

La aplicación ofrece ejecución individual, ejecución por lotes mediante carga múltiple y consulta de historial/experimentos. Los algoritmos también se pueden ejecutar por CLI sin abrir la interfaz.

## Pruebas

```bash
python -m compileall -q algoritmos pruebas interfaz experimentos
python -m unittest discover -s pruebas -v
python -m pytest -q
```

Para ejecutar una prueba concreta:

```bash
python -m unittest pruebas.test_interacciones_grafo -v
```

La integración continua está configurada para Python 3.10–3.13. Consulta GitHub Actions para conocer el resultado real de cada ejecución; una ejecución pendiente o cancelada no equivale a pruebas aprobadas.

## Experimentos

Las gráficas de referencia generadas por los benchmarks se muestran a continuación (se actualizan al volver a ejecutar los experimentos).

<p align="center">
  <img src="resultados/tiempo_asignacion_heap.png" alt="Tiempo de ejecución de la asignación con heap" width="48%" />
  <img src="resultados/tiempo_cobertura_maxima_voraz.png" alt="Tiempo de ejecución de Maximum Coverage voraz" width="48%" />
</p>

```bash
python experimentos/benchmark_complejidad.py
python -m experimentos.benchmark_cobertura_costos --repetitions 5 --seed 2026
python -m experimentos.benchmark_v2_v3 --repetitions 3 --seed 2026
python -m experimentos.benchmark_complejidad_v2_v3 --repetitions 3 --seed 2026
python -m experimentos.benchmark_influencia_vecinal --repetitions 5 --seed 2026
python -m experimentos.benchmark_vecinal_ampliado --repetitions 3 --seed 2026
```

Regenerar el banco sintético:

```bash
python -m experimentos.generar_datos_vecinales
```

Reporta siempre semilla, repeticiones, tamaño, densidad, presupuesto, versión de Python y entorno. Los datos sintéticos no representan mediciones de una red real.

## Evidencias y configuración

Las ejecuciones individuales y desde Streamlit generan expedientes en `resultados/ejecuciones/` y actualizan `resultados/resumen.csv`. Los expedientes conservan, según el caso, entrada original, informe, resultado, trazas, verificaciones y metadatos.

La configuración central se encuentra en `algoritmos/configuracion_modelo.py`. Se pueden cargar ajustes mediante `--model-config ruta/config.json`; claves desconocidas y límites inválidos se rechazan.

Una verificación satisfactoria confirma las restricciones comprobadas, no necesariamente optimalidad. Esta última solo se afirma si una referencia exacta termina completamente.

## Datos

- `datos/suministrados/`: catálogo e instancias de entrada preparadas.
- `datos/sinteticos/vecinales/`: instancias generadas, ejemplos tabulados y casos experimentales reproducibles.

Consulta el [catálogo de datos suministrados](datos/suministrados/README.md).

## Documentación

| Documento | Contenido |
|---|---|
| [Índice documental](documentacion/README.md) | Recorrido recomendado y mapa de documentos. |
| [Manual técnico](documentacion/manual_tecnico.md) | Arquitectura, contratos, módulos, CLI, lotes, interfaz y pruebas. |
| [Análisis teórico](documentacion/analisis_teorico.md) | Objetivos, propiedades, garantías y complejidad. |
| [Análisis experimental](documentacion/analisis_experimental.md) | Diseño de campañas, métricas y límites de interpretación. |
| [Diagramas](documentacion/diagramas.md) | Arquitectura, flujo y evidencias. |
| [Influencia vecinal](documentacion/modelo_influencia_vecinal.md) | Formulación logarítmica y métodos de solución. |
| [Interacciones en grafo](documentacion/modelo_interacciones_grafo.md) | Modelos aditivo y competencia. |
| [Guía de estudio](sustentacion/guia_estudio.md) | Preparación conceptual para la sustentación. |
| [Guía de ejecución en vivo](sustentacion/guia_cambios_en_vivo.md) | Procedimiento para ejecutar instancias nuevas. |

## Alcances y limitaciones

- Las búsquedas exactas están sujetas a límites configurables de estados, transiciones, nodos o asignaciones.
- Si la búsqueda no termina, no se debe etiquetar el resultado como óptimo.
- La garantía clásica de Maximum Coverage requiere sus hipótesis de cardinalidad y submodularidad.
- Las ecuaciones aditiva y de competencia de G2-V3 se documentan como supuestos del equipo cuando no existe una fórmula externa completa.
- Los modelos vecinales tabulados y multirronda son contratos diferenciados.
- Los resultados sintéticos y de benchmark son evidencia experimental, no demostraciones teóricas ni mediciones de redes reales.

## Integrantes

| Integrante | Código |
|---|---:|
| Mateo Andrés Fracica Calderón | 11419 |
| Andrés Felipe Ríos Castaño | 31381 |
