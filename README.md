# Proyecto Red — ADAG2

Implementación académica de algoritmos de optimización para un problema de selección de nodos y asignación discreta de presupuesto, con simulación por rondas, fallos y efectos de vecindad.

El repositorio reúne algoritmos voraces, verificadores exactos para instancias pequeñas y experimentos reproducibles. Los datos de los experimentos son sintéticos y sirven para estudiar el comportamiento de las implementaciones; no representan por sí solos resultados de un sistema real.
# Integrantes

| Nombre Completo | Código / ID |
| :--- | :---: |
| Mateo Andrés Fracica Calderón | 11419 |
| Andrés Felipe Ríos Castaño | 31381 |

## Contenido

- [Objetivo y alcance](#objetivo-y-alcance)
- [Algoritmos implementados](#algoritmos-implementados)
- [Modelo y supuestos](#modelo-y-supuestos)
- [Requisitos](#requisitos)
- [Instalación y ejecución](#instalación-y-ejecución)
- [Pruebas](#pruebas)
- [Experimentos](#experimentos)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Complejidad](#complejidad)
- [Limitaciones](#limitaciones)
- [Análisis teórico](#análisis-teórico)
- [Manual técnico](#manual-técnico)

## Objetivo y alcance

El proyecto estudia dos decisiones relacionadas:

1. **Selección de nodos:** escoger hasta un número determinado de nodos para maximizar la cobertura de elementos.
2. **Asignación de presupuesto:** distribuir unidades discretas entre los nodos seleccionados para maximizar la suma de sus utilidades.

Además, se incluye una simulación de varias rondas. En ella pueden ocurrir fallos de nodos y la asignación de una ronda puede influir en las ganancias marginales de sus vecinos en la ronda siguiente.

## Algoritmos implementados

| Módulo | Algoritmo | Propósito |
|---|---|---|
| `src/allocation.py` | `greedy_allocate` | Reparto discreto mediante un max-heap. Es óptimo bajo la hipótesis de ganancias marginales no crecientes. |
| `src/allocation.py` | `brute_force_allocate` | Verificador exacto por enumeración para instancias pequeñas. |
| `src/selection.py` | `greedy_max_coverage` | Selección voraz para Maximum Coverage con restricción de cardinalidad. |
| `src/selection.py` | `exact_max_coverage` | Solución exacta por enumeración para comparar instancias pequeñas. |
| `src/selection.py` | `greedy_budgeted_coverage` | Heurística basada en ganancia marginal/costo para la variante con presupuesto. |
| `src/simulation.py` | `run_rounds` | Simulación temporal de selección, asignación, fallos y efectos de vecindad. |
| `src/g2.py` | `solve_g2_variant1` | Adaptador y resolución de G2 variante 1: cobertura con costos de participación y presupuesto W. |
| `src/g2_variant2.py` | `solve_g2_variant2` | Optimización exacta conjunta de participantes y asignaciones para G2 variante 2. |
| `src/g2_variant3.py` | `solve_g2_variant3` | Modelos de interacción aditiva y competencia en grafo; compara voraz con referencia exacta. Las ecuaciones son supuestos documentados del equipo. |\n| `src/g3_variant1.py` | `solve_g3_variant1` | Auditoría ponderada por costo como cobertura total de riesgos de costo mínimo; compara voraz con referencia exacta. El objetivo es un supuesto documentado del equipo. |\n| `src/g3_variant2.py` | `solve_g3_variant2` | Presupuesto conjunto de auditoría y aceleración; compara cobertura voraz/exacta y mochila 0/1. La formalización es un supuesto documentado del equipo. |\n| `src/g3_variant3.py` | `solve_g3_variant3` | Aceleración de tres ramas paralelas; minimiza el camino crítico con voraz y enumeración exacta. El modelo es un supuesto documentado del equipo. |

## Modelo y supuestos

- El presupuesto de asignación se expresa en **unidades enteras**.
- Cada nodo tiene una secuencia de ganancias marginales no negativas y no crecientes. Esta condición representa una utilidad discreta cóncava.
- En Maximum Coverage, cada nodo representa un conjunto de elementos y la utilidad es el tamaño de la unión de los conjuntos seleccionados.
- En la simulación, cada nodo falla de manera independiente con una probabilidad fija por ronda. Los nodos que fallan no participan en esa ronda.
- La asignación de una ronda modifica las ganancias marginales base de los vecinos en la ronda siguiente mediante un factor de influencia. La semilla aleatoria permite repetir los mismos escenarios sintéticos.
- Los generadores de instancias reciben una semilla para facilitar la reproducibilidad.

Estos supuestos describen el modelo computacional utilizado en esta implementación. Si el enunciado del proyecto define otra interpretación para los fallos, costos o interacciones entre nodos, el modelo debe ajustarse antes de presentar los resultados como equivalentes.

## Requisitos

- Python **3.10 o superior**.
- Matplotlib **3.8 o superior** (opcional; se utiliza para generar las gráficas del benchmark).

No se requieren dependencias externas para ejecutar los algoritmos y las pruebas unitarias.

## Instalación y ejecución

Clonar el repositorio y entrar a la carpeta:

```bash
git clone https://github.com/Mttzputnik/ProyectoRed_ADAG2.git
cd ProyectoRed_ADAG2
git switch main
```

Crear y activar un entorno virtual (recomendado):

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Instalar las dependencias:

```bash
python -m pip install -r requirements.txt
```

Ejecutar el ejemplo principal:

```bash
python main.py
```

Resolver G2 variante 1:

```bash
python -m src.g2
```

Resolver G2 variante 3:

```bash
python -m src.g2_variant3
```

El comando también acepta una ruta JSON como argumento. Imprime la selección voraz, la traza de cobertura y presupuesto, y una referencia exacta por enumeración para este conjunto pequeño.

El programa muestra una demostración de selección voraz, comparación con el óptimo exacto en una instancia pequeña, reparto del presupuesto y simulación de cinco rondas.

## Pruebas

Ejecutar desde la raíz del repositorio:

```bash
python -m unittest discover -s tests -v
```

Las pruebas cubren, entre otros aspectos:

- Comparación del reparto voraz con el verificador exacto en una instancia pequeña.
- Rechazo de secuencias no cóncavas y presupuestos que exceden la capacidad total.
- Casos de presupuesto cero y capacidad completa.
- Validación de cardinalidad entera y casos de borde de Maximum Coverage.
- Comparación del resultado voraz con el óptimo exacto.
- Respeto del presupuesto en la variante con costos.
- Reproducibilidad de la simulación cuando se utiliza la misma semilla.
- Validación del JSON, presupuesto, traza voraz y referencia exacta de G2 variante 1.
- Validación de grafos, capacidades, concavidad y comparación voraz/exacto de G2 variante 3.\n- Validación de categorías, costos, cobertura total y comparación voraz/exacto de G3 variante 1.\n- Validación del flujo paralelo, presupuesto, camino crítico y comparación voraz/exacto de G3 variante 3.

### Evidencia de ejecución

Las cifras históricas que aparecen en el repositorio corresponden a ejecuciones previas de instancias sintéticas. Después de los cambios de validación y ampliación de pruebas de esta revisión, la suite debe ejecutarse nuevamente en el entorno de entrega antes de declarar un resultado actualizado. No se presenta aquí un resultado de pruebas que no haya sido ejecutado sobre este commit.

El programa principal imprime la selección, sus ganancias marginales por paso, la referencia exacta, el vector de asignación, las marginales extraídas por el heap, la capacidad disponible y el detalle de cada ronda.


## Experimentos

Ejecutar el benchmark:

```bash
python experiments/benchmark.py
```

El experimento evalúa tamaños de entrada `N = 20, 40, 80, 160, 320`. Para cada tamaño mide la mediana de tres ejecuciones de los algoritmos de asignación y Maximum Coverage voraz.

Los resultados se guardan en la carpeta `results/`:

- `benchmark.csv`: tiempos medidos y parámetros de cada caso.
- `allocation_heap.png`: gráfica de tiempo del algoritmo de asignación (si Matplotlib está instalado).
- `maximum_coverage_greedy.png`: gráfica de tiempo de Maximum Coverage (si Matplotlib está instalado).

Los tiempos dependen del equipo y del entorno de ejecución. Para comparar ejecuciones, se recomienda utilizar el mismo equipo, versión de Python y condiciones de carga.

### Resultados obtenidos

En una ejecución del benchmark se obtuvieron los siguientes tiempos:

| N | Presupuesto | K | Asignación con heap (s) | Maximum Coverage Greedy (s) |
|---:|---:|---:|---:|---:|
| 20 | 400 | 5 | 0.0019010530 | 0.0001553600 |
| 40 | 800 | 10 | 0.0071842540 | 0.0010985730 |
| 80 | 1600 | 20 | 0.0284899630 | 0.0071208710 |
| 160 | 3200 | 40 | 0.1124934110 | 0.0376548490 |
| 320 | 6400 | 80 | 0.4672669350 | 0.3410846570 |

Los tiempos corresponden a una ejecución concreta y están expresados en segundos. En los cinco tamaños evaluados, el tiempo medido aumentó al incrementar el tamaño de entrada. Para N = 320, la asignación con heap registró aproximadamente 0.4673 s y Maximum Coverage Greedy aproximadamente 0.3411 s.

Esta tabla permite comparar el comportamiento observado en el entorno de prueba. No constituye por sí sola una demostración experimental de las cotas asintóticas: los tiempos dependen del equipo, del entorno y de las condiciones de ejecución.


## Estructura del repositorio

```text
ProyectoRed_ADAG2/
├── src/
│   ├── allocation.py       # Asignación de presupuesto
│   ├── selection.py        # Algoritmos de selección
│   ├── simulation.py       # Simulación por rondas
│   ├── g2.py                # Adaptador y resolución de G2 variante 1
│   ├── g2_variant2.py       # Optimizador exacto conjunto de G2 variante 2
│   ├── g2_variant3.py       # Interacciones aditiva y competencia en grafo\n│   ├── g3_variant1.py       # Auditoría ponderada por costo\n│   ├── g3_variant2.py       # Presupuesto conjunto de auditoría y aceleración\n│   ├── g3_variant3.py       # Aceleración de ramas paralelas y camino crítico
│   ├── instances.py        # Generación de instancias sintéticas
│   └── __init__.py
├── tests/
│   ├── test_algorithms.py  # Pruebas de algoritmos base
│   └── test_g2.py          # Pruebas de G2 variante 1
├── experiments/
│   └── benchmark.py        # Experimentos de rendimiento
├── docs/
│   ├── analisis_teorico.md # Formalización y pruebas teóricas
│   ├── manual_tecnico.md   # Arquitectura, contratos y operación
│   ├── g2_variante_3_modelo.md # Ecuaciones y supuestos de G2 variante 3\n│   └── g3_variante_1_modelo.md # Modelo y supuestos de G3 variante 1
├── main.py                 # Ejecución de demostración y trazas
├── requirements.txt
└── README.md
```

## Complejidad

Las complejidades principales, bajo las representaciones utilizadas, son:

| Algoritmo | Complejidad temporal | Observación |
|---|---:|---|
| Asignación con max-heap | `O(N + B log N)` | `N`: número de nodos; `B`: unidades asignadas. |
| Maximum Coverage voraz | `O(Nk)` evaluaciones marginales | El costo real también depende de las operaciones sobre conjuntos. |
| Maximum Coverage exacto | `O(C(N,k) · U)` como cota simple | Exponencial; se reserva para instancias pequeñas. |

Donde `k` es el número de nodos que se seleccionan y `U` es el tamaño del universo de elementos cubiertos.

## Limitaciones

- El generador de instancias es sintético; los resultados no deben interpretarse como mediciones de una red real.
- El algoritmo exacto de selección tiene crecimiento combinatorio y no está pensado para entradas grandes.
- La heurística de cobertura con costos **no tiene atribuida en este proyecto una garantía automática de aproximación de `1 - 1/e`**.
- La garantía clásica de `1 - 1/e` corresponde a Maximum Coverage monótono submodular con restricción de cardinalidad. No se extiende automáticamente a la variante con costos ni a la simulación con efectos entre vecinos.
- El modelo de fallos y de influencia de vecinos es una hipótesis de simulación explícita; debe contrastarse con la definición final del problema.

## Análisis teórico

El documento [docs/analisis_teorico.md](docs/analisis_teorico.md) desarrolla la formalización del reparto discreto, la justificación de optimalidad del algoritmo con heap, la submodularidad de Maximum Coverage, la discusión de NP-dureza y el alcance de las garantías de aproximación.


## Manual técnico

El [manual técnico y operativo](docs/manual_tecnico.md) reúne la arquitectura, contratos de entrada y salida de las funciones, instalación, ejecución, pruebas, benchmark, trazas recomendadas y límites de compatibilidad con entradas externas. G2 variante 1 cuenta con un adaptador para el JSON de prueba; G2 variante 2 también cuenta con un optimizador exacto para el JSON de prueba. G2 variante 3 cuenta con una implementación inicial cuyos supuestos están documentados; G3 variante 1 cuenta con una implementación basada en el modelo propuesto de cobertura ponderada de costo mínimo. G3 variantes 2 y 3 cuentan con implementaciones basadas en supuestos documentados; G3 variante 4 sigue pendiente.

## G2 variante 3: modelo de interacción

La variante 3 tiene dos escenarios sobre un grafo no dirigido. Como el enunciado y el LEEME no especifican las ecuaciones de interacción, el equipo adoptó supuestos explícitos para influencia aditiva y competencia. **No son fórmulas oficiales del docente**. La formalización, las restricciones, los resultados de referencia y las limitaciones están en [docs/g2_variante_3_modelo.md](docs/g2_variante_3_modelo.md).


## G3 variante 1: auditoría ponderada por costo

La implementación se encuentra en `src/g3_variant1.py`. Ejecutar:

```bash
python -m src.g3_variant1
python -m unittest discover -s tests -p "test_g3_variant1.py" -v
```

El modelo seleccionado es Weighted Set Cover: elegir auditorías de costo mínimo que cubran todas las categorías de riesgo. El JSON no declara un presupuesto de auditoría ni especifica expresamente el objetivo de cobertura total; por eso, esta formalización es un supuesto del equipo, no una ecuación oficial del docente. La definición, resultados, complejidad y límites están en [docs/g3_variante_1_modelo.md](docs/g3_variante_1_modelo.md).


## G3 variante 2: presupuesto conjunto

La implementación se encuentra en `src/g3_variant2.py`. Ejecutar:

```bash
python -m src.g3_variant2
python -m unittest discover -s tests -p "test_g3_variant2.py" -v
```

El modelo cubre todos los riesgos mediante auditorías y utiliza el presupuesto restante en una mochila 0/1 que maximiza la reducción total de duración. Se comparan una selección voraz de auditorías y una cobertura exacta de costo mínimo. Para los datos actuales, el voraz gasta 10 en auditorías y logra una reducción de 27; la estrategia exacta gasta 7 y logra una reducción de 31. La cobertura total, la suma de reducciones y la independencia de decisiones por etapa son supuestos del equipo, documentados en [docs/g3_variante_2_modelo.md](docs/g3_variante_2_modelo.md).


## G3 variante 3: aceleración de ramas paralelas

La implementación se encuentra en `src/g3_variant3.py`. Ejecutar:

```bash
python -m src.g3_variant3
python -m unittest discover -s tests -p "test_g3_variant3.py" -v
```

El modelo interpreta la duración del proyecto como la duración del camino crítico entre las tres ramas paralelas. Compara un voraz por reducción marginal del makespan/costo con una enumeración exacta de los subconjuntos factibles. Para el JSON actual, la duración inicial es 69; el voraz la reduce a 52 con costo 15 y la solución exacta a 48 con costo 19. La interpretación del camino crítico y la independencia de las reducciones son supuestos del equipo, no ecuaciones explícitas del docente. Consultar [docs/g3_variante_3_modelo.md](docs/g3_variante_3_modelo.md).
