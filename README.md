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
| `algoritmos/asignacion_presupuesto.py` | `greedy_allocate` | Reparto discreto mediante un max-heap. Es óptimo bajo la hipótesis de ganancias marginales no crecientes. |
| `algoritmos/asignacion_presupuesto.py` | `brute_force_allocate` | Verificador exacto por enumeración para instancias pequeñas. |
| `algoritmos/seleccion_cobertura.py` | `greedy_max_coverage` | Selección voraz para Maximum Coverage con restricción de cardinalidad. |
| `algoritmos/seleccion_cobertura.py` | `exact_max_coverage` | Solución exacta por enumeración para comparar instancias pequeñas. |
| `algoritmos/seleccion_cobertura.py` | `greedy_budgeted_coverage` | Voraz por razón ganancia/costo para cobertura presupuestada. |
| `algoritmos/variantes_cobertura_costos.py` | Algoritmos A y B | A compara el voraz por razón con el mejor nodo individual; B enumera semillas de hasta tres nodos y completa por razón. |
| `algoritmos/verificacion_independiente.py` | Verificación independiente | Recalcula restricciones y objetivos de V1, V2 y V3 desde la entrada, sin modificar soluciones. |
| `algoritmos/ejecutor_casos.py` | `solve_case` | Entrada unificada: detecta la variante G2, ejecuta el solver y valida el resultado. |
| `algoritmos/simulacion_multirronda.py` | `run_rounds` | Simulación temporal de selección, asignación, fallos y efectos de vecindad; admite topes acumulados por nodo. |
| `algoritmos/cobertura_con_costos.py` | `solve_g2_variant1` | Adaptador y resolución de G2 variante 1: cobertura con costos de participación y presupuesto W. |
| `algoritmos/optimizacion_rondas_fallas.py` | `solve_g2_variant2` | Optimización exacta conjunta de asignaciones para G2 variante 2. |
| `algoritmos/heuristica_secuencial_rondas.py` | `solve_g2_variant2_greedy` | Estrategia secuencial: selección por cobertura, reparto con heap y presupuesto acumulado entre rondas. |
| `algoritmos/optimizacion_interacciones_grafo.py` | `solve_g2_variant3` | Modelos de interacción aditiva y competencia en grafo; compara voraz con referencia exacta. Las ecuaciones son supuestos documentados del equipo. |
| `algoritmos/asignacion_influencia_vecinal.py` | `greedy_neighbor_allocate` | Implementación adicional del modelo de influencia entre vecinos de la referencia, con voraz lazy greedy y verificador exacto. |

## Asignación con influencia entre vecinos

El módulo `algoritmos/asignacion_influencia_vecinal.py` incorpora el modelo de la referencia:

```
y_i = x_i + alpha * sum(w_ij * x_j)
U(x) = sum(a_i * log(1 + y_i))
```

Se puede construir la adyacencia no dirigida con `build_neighbors`, ejecutar `greedy_neighbor_allocate` y comparar con `exact_neighbor_allocate` en instancias pequeñas. Es una API algorítmica independiente: no reemplaza automáticamente los dos escenarios de `optimizacion_interacciones_grafo.py`, cuyos supuestos y formato de entrada son distintos.

## Variantes de cobertura presupuestada (G2-V1)

Además del voraz por razón y de la referencia exacta, el ejecutor calcula:

- **Algoritmo A:** mejor resultado entre el voraz por razón marginal/costo y el mejor nodo individual.
- **Algoritmo B:** enumera semillas factibles de tamaño uno, dos y tres; cada semilla de tamaño tres se completa con el voraz por razón.
- **Referencia exacta:** enumera subconjuntos factibles cuando el número de nodos no supera el umbral configurado.

El algoritmo B limita por defecto la enumeración a 100 000 semillas triples. Se puede ajustar con `--max-seed-combinations`. Las garantías teóricas dependen de las hipótesis de monotonía y submodularidad y del régimen de restricciones; consultar [el análisis teórico](documentacion/analisis_teorico.md#8-cobertura-presupuestada-g2-v1).

Ejecutar todas las variantes G2 desde una sola entrada:

```bash
python -m algoritmos.ejecutor_casos datos/administrados/costos_participacion.json --output resultados/resultado_costos_participacion.json
python -m algoritmos.ejecutor_casos datos/administrados/rondas_con_fallas.json --output resultados/resultado_rondas_con_fallas.json
python -m algoritmos.ejecutor_casos datos/administrados/interacciones_grafo.json --output resultados/resultado_interacciones_grafo.json
```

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
- Streamlit **1.38 o superior** (para ejecutar la interfaz web local).

Los algoritmos y las pruebas unitarias usan la biblioteca estándar; Matplotlib y Streamlit se utilizan únicamente en experimentos e interfaz.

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
python demostracion.py
```

Resolver G2 variante 1 con el JSON de ejemplo:

```bash
python -m algoritmos.cobertura_con_costos
```

Indicar un JSON externo y limitar la referencia exacta a 18 nodos:

```bash
python -m algoritmos.cobertura_con_costos ruta/al/archivo.json --exact-max-nodes 18
```

Resolver G2 variante 2:

```bash
python -m algoritmos.optimizacion_rondas_fallas
```

La búsqueda exacta se protege con límites de 1 000 000 de estados y 10 000 000 de transiciones. Se pueden ajustar, por ejemplo:

```bash
python -m algoritmos.optimizacion_rondas_fallas ruta/al/archivo.json --max-states 2000000 --max-transitions 20000000
```

Resolver G2 variante 3:

```bash
python -m algoritmos.optimizacion_interacciones_grafo
```

Indicar un JSON externo y limitar la referencia exacta a 250 000 estados estimados:

```bash
python -m algoritmos.optimizacion_interacciones_grafo ruta/al/archivo.json --exact-max-states 250000
```

En ambas variantes el algoritmo voraz se ejecuta aunque se omita la referencia exacta. Si se supera el umbral, los campos de la solución exacta aparecen como `null` en la salida JSON. En G2 V3 el presupuesto es un máximo: si supera la capacidad total, se asigna hasta donde sea factible y se informa el saldo sin utilizar.

El programa muestra una demostración de selección voraz, comparación con el óptimo exacto en una instancia pequeña, reparto del presupuesto y simulación de cinco rondas.

## Interfaz de usuario

Instalar las dependencias y ejecutar la aplicación local:

```bash
streamlit run interfaz/aplicacion.py
```

La interfaz permite seleccionar los JSON de ejemplo o cargar uno propio, ajustar los límites de las referencias exactas y consultar las selecciones, asignaciones, grafos y verificaciones de cada variante.

## Pruebas

Ejecutar desde la raíz del repositorio:

```bash
python -m unittest discover -s pruebas -v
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
- Validación de grafos, capacidades, concavidad y comparación voraz/exacto de G2 variante 3.

### Evidencia de ejecución

Las cifras históricas que aparecen en el repositorio corresponden a ejecuciones previas de instancias sintéticas. Después de los cambios de validación y ampliación de pruebas de esta revisión, la suite debe ejecutarse nuevamente en el entorno de entrega antes de declarar un resultado actualizado. No se presenta aquí un resultado de pruebas que no haya sido ejecutado sobre este commit.

El programa principal imprime la selección, sus ganancias marginales por paso, la referencia exacta, el vector de asignación, las marginales extraídas por el heap, la capacidad disponible y el detalle de cada ronda.


## Experimentos

Comparar las heurísticas de G2-V1 contra el óptimo exacto en instancias sintéticas reproducibles:

```bash
python -m experimentos.benchmark_complejidad_cobertura_costos --repetitions 5 --seed 2026
```

El CSV `resultados/benchmark_cobertura_costos.csv` incluye cobertura, costo, razón de aproximación observada y mediana de tiempo. La razón observada es evidencia experimental, no sustituye una garantía teórica.

Ejecutar el benchmark:

```bash
python experimentos/benchmark_complejidad.py
```

El experimento evalúa tamaños de entrada `N = 20, 40, 80, 160, 320`. Para cada tamaño mide la mediana de tres ejecuciones de los algoritmos de asignación y Maximum Coverage voraz.

Los resultados se guardan en la carpeta `resultados/`:

- `tiempos_benchmark.csv`: tiempos medidos y parámetros de cada caso.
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
├── algoritmos/
│   ├── asignacion_presupuesto.py       # Asignación de presupuesto
│   ├── seleccion_cobertura.py        # Algoritmos de selección
│   ├── simulacion_multirronda.py       # Simulación por rondas
│   ├── cobertura_con_costos.py                # Adaptador y resolución de G2 variante 1
│   ├── optimizacion_rondas_fallas.py       # Optimizador exacto conjunto de G2 variante 2
│   ├── optimizacion_interacciones_grafo.py       # Interacciones aditiva y competencia en grafo
│   ├── generador_instancias.py        # Generación de instancias sintéticas
│   └── __init__.py
├── pruebas/
│   ├── test_algoritmos_basicos.py  # Pruebas de algoritmos base
│   └── test_cobertura_con_costos.py          # Pruebas de G2 variante 1
├── experimentos/
│   └── benchmark_complejidad.py        # Experimentos de rendimiento
├── documentacion/
│   ├── analisis_teorico.md # Formalización y pruebas teóricas
│   ├── manual_tecnico.md   # Arquitectura, contratos y operación
│   └── modelo_interacciones_grafo.md # Ecuaciones y supuestos de G2 variante 3
├── demostracion.py                 # Ejecución de demostración y trazas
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

El documento [documentacion/analisis_teorico.md](documentacion/analisis_teorico.md) desarrolla la formalización del reparto discreto, la justificación de optimalidad del algoritmo con heap, la submodularidad de Maximum Coverage, la discusión de NP-dureza y el alcance de las garantías de aproximación.


## Manual técnico

El [manual técnico y operativo](documentacion/manual_tecnico.md) reúne la arquitectura, contratos de entrada y salida de las funciones, instalación, ejecución, pruebas, benchmark, trazas recomendadas y límites de compatibilidad con entradas externas. G2 variantes 1 y 2 cuentan con implementaciones para sus respectivos datos de prueba. G2 variante 3 cuenta con una implementación cuyos supuestos de interacción están documentados por el equipo.

## G2 variante 3: modelo de interacción

La variante 3 tiene dos escenarios sobre un grafo no dirigido. Como el enunciado y el LEEME no especifican las ecuaciones de interacción, el equipo adoptó supuestos explícitos para influencia aditiva y competencia. **No son fórmulas oficiales del docente**. La formalización, las restricciones, los resultados de referencia y las limitaciones están en [documentacion/modelo_interacciones_grafo.md](documentacion/modelo_interacciones_grafo.md).


## Ejecutor unificado de G2

Las tres variantes pueden ejecutarse desde un único punto de entrada. El ejecutor identifica la variante a partir del campo raíz `caso` del JSON y conserva el contrato específico de cada variante:

- `variante_1`: costos de participación y cobertura.
- `variante_2`: rondas con fallas fijadas.
- `variante_3`: escenarios aditivo y de competencia sobre un grafo.

Ejecutar cualquier JSON válido de las variantes:

```bash
python -m algoritmos.ejecutor_casos ruta/al/archivo.json
```

Guardar el informe en un archivo:

```bash
python -m algoritmos.ejecutor_casos ruta/al/archivo.json --output resultados/mi_ejecucion.json
```

Los límites de las referencias exactas pueden ajustarse sin cambiar el código:

```bash
python -m algoritmos.ejecutor_casos caso.json --exact-max-nodes 18 --max-states 1000000 --max-transitions 10000000 --exact-max-states 250000
```

El informe contiene la variante detectada, el resultado del algoritmo y un bloque `verificacion`. El verificador recalcula las restricciones principales usando los datos de entrada: costos y cobertura en V1; participantes, fallas, capacidades, presupuesto y utilidad en V2; capacidades, presupuesto y función objetivo en V3.

La verificación comprueba la coherencia y factibilidad del resultado; no convierte una heurística voraz en un algoritmo óptimo ni añade garantías de aproximación que no estén demostradas. Si se supera un límite de búsqueda exacta, la ejecución informa el error de límite en lugar de presentar una solución exacta inexistente. Las ecuaciones de interacción de V3 siguen siendo los supuestos de modelado documentados en `algoritmos/optimizacion_interacciones_grafo.py`.
