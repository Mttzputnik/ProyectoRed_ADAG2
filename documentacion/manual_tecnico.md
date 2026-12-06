# Manual técnico y operativo — Proyecto Red ADAG2

## 1. Propósito y alcance

Este manual explica cómo instalar, ejecutar, inspeccionar y validar la implementación. El repositorio contiene tres bloques funcionales:

1. selección de nodos mediante Maximum Coverage;
2. asignación discreta de presupuesto mediante ganancias marginales cóncavas;
3. simulación de varias rondas con fallos e influencia de vecinos.

Los generadores incluidos producen instancias sintéticas. La ejecución de esas instancias no constituye evidencia de compatibilidad con un archivo docente externo.

## 2. Requisitos del entorno

- Python 3.10 o superior.
- Matplotlib 3.8 o superior para exportar las gráficas del benchmark.
- Streamlit 1.38 o superior para ejecutar la interfaz web local.
- Los algoritmos y las pruebas unitarias usan la biblioteca estándar de Python.

### Instalación en Windows (PowerShell)

```powershell
git clone https://github.com/Mttzputnik/ProyectoRed_ADAG2.git
cd ProyectoRed_ADAG2
git switch main
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Instalación en Linux/macOS

```bash
git clone https://github.com/Mttzputnik/ProyectoRed_ADAG2.git
cd ProyectoRed_ADAG2
git switch main
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Si solo se van a ejecutar algoritmos y pruebas, Matplotlib no es necesario. Para instalarlo manualmente:

```bash
python -m pip install "matplotlib>=3.8"
```

## 3. Arquitectura y responsabilidades

```text
demostracion.py
  ├── algoritmos/generador_instancias.py     genera cobertura, marginales y grafo sintéticos
  ├── algoritmos/seleccion_cobertura.py     selecciona nodos por cobertura
  ├── algoritmos/asignacion_presupuesto.py    reparte el presupuesto entre nodos seleccionados
  ├── algoritmos/simulacion_multirronda.py    coordina rondas, fallos y efectos de vecindad
  ├── algoritmos/variantes_cobertura_costos.py implementa algoritmos A y B para G2-V1
  ├── algoritmos/verificacion_independiente.py   verifica independientemente V1, V2 y V3
  ├── algoritmos/ejecutor_casos.py      coordina la ejecución unificada de G2
  ├── algoritmos/cobertura_con_costos.py                adapta y resuelve G2 variante 1
  ├── algoritmos/optimizacion_rondas_fallas.py       optimiza G2-V2 mediante programación dinámica
  ├── algoritmos/heuristica_secuencial_rondas.py compara la estrategia secuencial de V2
  ├── algoritmos/optimizacion_interacciones_grafo.py       resuelve los modelos de interacción en grafo
  └── algoritmos/asignacion_influencia_vecinal.py implementa influencia entre vecinos de la referencia

experimentos/benchmark_complejidad.py   mide tiempos en instancias sintéticas
pruebas/test_algoritmos_basicos.py       verifica contratos y propiedades básicas
pruebas/test_variantes_cobertura_costos.py compara las heurísticas A/B de V1
pruebas/test_verificacion_independiente.py      prueba verificaciones independientes
documentacion/analisis_teorico.md   formalización, pruebas y complejidad
documentacion/manual_tecnico.md    manual técnico y operativo
```

### Ejecución unificada de G2

Desde la raíz del repositorio se puede ejecutar cualquier archivo de caso:

```bash
python -m algoritmos.ejecutor_casos datos/administrados/costos_participacion.json --output resultados/resultado_costos_participacion.json
python -m algoritmos.ejecutor_casos datos/administrados/rondas_con_fallas.json --output resultados/resultado_rondas_con_fallas.json
python -m algoritmos.ejecutor_casos datos/administrados/interacciones_grafo.json --output resultados/resultado_interacciones_grafo.json
```

En V1 se calculan el voraz por razón, los algoritmos A y B y, si el tamaño lo permite, una referencia exacta. En V2 se calcula además una estrategia secuencial por cobertura y heap, que se verifica de manera independiente y se compara con la búsqueda exacta conjunta. El parámetro `--max-seed-combinations` limita las semillas triples de B. V2 expone los límites de estados y transiciones de su búsqueda exacta. V3 limita el cálculo de referencias exactas por estados estimados.

Cada ejecución devuelve el resultado y un bloque `verificacion`. La verificación es independiente: recalcula restricciones y valores desde el JSON original.

### Interfaz web

Ejecutar desde la raíz:

```bash
streamlit run interfaz/aplicacion.py
```

La interfaz permite cargar un JSON G2 o elegir uno de los casos de ejemplo. Los límites configurables se aplican a los algoritmos exactos y a la enumeración parcial de V1-B. La aplicación muestra resultados y verificaciones; no reemplaza la ejecución automatizada de pruebas.

### Asignación con influencia entre vecinos

El módulo `algoritmos/asignacion_influencia_vecinal.py` implementa la función de utilidad acoplada por vecinos. Ejemplo desde Python:

```python
from algoritmos.asignacion_influencia_vecinal import (
    build_neighbors,
    greedy_neighbor_allocate,
    exact_neighbor_allocate,
)

neighbors = build_neighbors(3, [(0, 1, 0.5), (1, 2, 1.0)])
a = [1.0, 1.5, 1.2]
capacities = [3, 3, 3]

greedy = greedy_neighbor_allocate(a, neighbors, capacities, 5, alpha=0.2)
exact = exact_neighbor_allocate(a, neighbors, capacities, 5, alpha=0.2)

print(greedy.asignacion_presupuesto, greedy.total_utility)
print(exact.asignacion_presupuesto, exact.total_utility)
```

La enumeración exacta es exponencial y solo debe usarse con instancias pequeñas. La función objetivo requiere una función `g` creciente y cóncava; por defecto utiliza `log1p`. Las listas de adyacencia deben ser simétricas.

### Benchmark de G2-V1

```bash
python -m experimentos.benchmark_complejidad_cobertura_costos --repetitions 5 --seed 2026
```

El experimento compara el voraz por razón, A y B contra la referencia exacta en instancias sintéticas. Exporta `resultados/benchmark_cobertura_costos.csv`, con parámetros, semilla, cobertura, costo, razón observada y mediana de tiempo.

### Flujo de ejecución principal

1. `demostracion.py` crea los conjuntos de cobertura y las listas de ganancias marginales.
2. `greedy_max_coverage` devuelve los identificadores seleccionados, la cobertura y la ganancia marginal aportada en cada paso.
3. Se extraen las filas marginales de los nodos seleccionados y `greedy_allocate` distribuye exactamente el presupuesto solicitado.
4. `exact_max_coverage` calcula una referencia óptima por enumeración para la instancia pequeña de demostración.
5. `run_rounds` simula fallos, vuelve a seleccionar nodos y reparte el presupuesto en cada ronda. El parámetro opcional `node_total_capacities` permite imponer un tope acumulado por nodo; la salida de cada ronda incluye `cumulative_allocation`.

## 4. Contratos de datos y esquemas

### 4.1 Reparto de presupuesto

Función pública:

```python
greedy_allocate(marginal_gains, budget) -> AllocationResult
```

Esquema de entrada:

```python
marginal_gains = [
    [9.0, 6.0, 3.0],  # capacidades del nodo 0: 3 unidades
    [8.0, 5.0],       # capacidades del nodo 1: 2 unidades
    [],               # nodo 2 sin capacidad
]
budget = 4
```

Condiciones:

- `marginal_gains` es una secuencia de filas finitas.
- Cada valor es real, finito y no negativo.
- Cada fila es no creciente.
- `budget` es entero no negativo.
- La capacidad total es `sum(len(row) for row in marginal_gains)`.
- Debe cumplirse `budget <= capacidad_total`.

Esquema de salida:

```python
AllocationResult(
    allocation=(...),       # una cantidad por fila
    utility=...,            # suma de las marginales seleccionadas
    marginal_gains=(...),   # marginales extraídas por el heap
)
```

La posición de cada valor de `allocation` corresponde a la fila del mismo índice. Si el presupuesto supera la capacidad, se lanza `ValueError`; no se trunca silenciosamente.

### 4.2 Maximum Coverage

Funciones públicas:

```python
greedy_max_coverage(sets_by_node, k) -> SelectionResult
exact_max_coverage(sets_by_node, k) -> SelectionResult
```

Esquema de entrada:

```python
sets_by_node = {
    0: {"e1", "e2", "e3"},
    1: {"e2", "e4"},
    2: {"e5"},
}
k = 2
```

Cada clave identifica un nodo y su valor es un conjunto finito de elementos. Los elementos repetidos entre nodos se cuentan una sola vez en la unión. Los conjuntos vacíos son válidos.

Esquema de salida:

```python
SelectionResult(
    selected=(...),       # identificadores de nodos seleccionados
    utility=...,          # tamaño de la unión cubierta
    marginal_gains=(...), # cobertura nueva aportada en cada paso voraz
)
```

La implementación devuelve exactamente `k` nodos distintos. Para el modelo monótono, la versión de exactamente `k` tiene el mismo valor óptimo que la de a lo sumo `k`, si `0 <= k <= N`; puede incluir nodos de ganancia cero al completar la cardinalidad.

### 4.3 Cobertura con costos

```python
greedy_budgeted_coverage(sets_by_node, costs, budget) -> SelectionResult
```

`costs` debe contener un costo positivo para cada nodo y `budget` debe ser no negativo. El algoritmo implementado elige por ganancia marginal/costo entre candidatos factibles. Es una heurística: no debe reportarse con la garantía clásica de Maximum Coverage por cardinalidad sin implementar y justificar un algoritmo específico de la variante con costos.

### 4.4 G2 variante 1: costos de participación

El adaptador se encuentra en `algoritmos/cobertura_con_costos.py`. Ejecutar desde la raíz:

```bash
python -m algoritmos.cobertura_con_costos
```

También admite una ruta explícita:

```bash
python -m algoritmos.cobertura_con_costos datos/administrados/costos_participacion.json
```

El cargador valida el identificador del caso, la variante, el presupuesto entero no negativo, el número declarado de nodos, la unicidad de identificadores, los costos enteros positivos y las listas de cobertura.

El modelo es Maximum Coverage con costos: cada nodo tiene un costo de participación y se puede seleccionar un subconjunto cuyo costo total no supere W, maximizando la cantidad de elementos distintos cubiertos. La solución principal usa `greedy_budgeted_coverage`, ordenada de forma determinista ante empates. La referencia exacta enumera subconjuntos y se calcula por defecto hasta 18 nodos. En entradas mayores se omite para evitar una enumeración exponencial; puede ajustarse con `exact_max_nodes` en la función o `--exact-max-nodes` en CLI. El valor `0` omite la referencia y `None` en la función la solicita sin límite.

La salida JSON incluye selección voraz, costo consumido, cobertura, ganancias marginales, presupuesto restante y traza por paso. Los campos de referencia exacta son `null` cuando se omite. La traza permite verificar que el costo acumulado nunca supera W.

### 4.5 G2 variante 2: rondas con fallas y selección conjunta

El adaptador se encuentra en `algoritmos/optimizacion_rondas_fallas.py`. Ejecutar desde la raíz:

```bash
python -m algoritmos.optimizacion_rondas_fallas
```

También admite una ruta JSON explícita:

```bash
python -m algoritmos.optimizacion_rondas_fallas datos/administrados/rondas_con_fallas.json
```

El modelo implementado interpreta `presupuesto_ruido_B` como presupuesto total disponible durante las `numero_rondas` declaradas en el JSON y `presupuesto_total_nodo` como capacidad acumulada de cada nodo durante toda la ejecución. La tabla `utilidad[x]` representa la utilidad total del nodo cuando ha recibido `x` unidades acumuladas; por ello, la utilidad de cada nodo se contabiliza una sola vez al final.

En cada ronda solo pueden recibir unidades los nodos que no aparecen en `fallas.por_ronda`. Como máximo `cupo_participantes_por_ronda_k` nodos pueden recibir una asignación positiva. El presupuesto no utilizado queda disponible en las rondas siguientes.

La selección de participantes y el reparto se optimizan conjuntamente mediante programación dinámica exacta: se consideran las distribuciones factibles por ronda y se conserva el mejor resultado futuro para cada vector de asignaciones acumuladas. El método es apropiado para estos datos pequeños; el número de estados crece con el producto de las capacidades de los nodos. No es un algoritmo pensado para escalar a cientos de nodos o grandes presupuestos. Para evitar que una entrada grande consuma recursos indefinidamente, la API limita por defecto la búsqueda a 1 000 000 de estados y 10 000 000 de transiciones. Los límites se pueden ajustar con `max_states` y `max_transitions`; en CLI se usan `--max-states` y `--max-transitions`. Si se supera alguno, se informa mediante `ValueError` en lugar de devolver una solución parcial.

La salida incluye participantes y asignaciones por ronda, asignación acumulada por nodo, utilidad total, presupuesto gastado/restante y una traza de fallos y consumo. La selección resultante puede incluir menos de `k` participantes si asignar a otro nodo no mejora la utilidad.

**Alcance del modelo:** la interpretación acumulada de la capacidad y de la utilidad es explícita para esta implementación y debe contrastarse con el enunciado docente si este define reinicio de capacidades o utilidad por ronda.

### 4.6 Simulación

```python
run_rounds(
    sets_by_node,
    marginal_gains,
    rounds=...,
    k=...,
    budget_per_round=...,
    failure_probability=...,
    seed=...,
    graph=...,
    neighbor_alpha=...,
) -> list[RoundResult]
```

- `sets_by_node`: mapeo de nodos a conjuntos de cobertura.
- `marginal_gains`: una fila por nodo, alineada con el orden de los nodos esperado por el módulo de simulación.
- `rounds`: número positivo de rondas.
- `k`: máximo de nodos seleccionados por ronda.
- `budget_per_round`: presupuesto entero de cada ronda.
- `failure_probability`: probabilidad entre 0 y 1.
- `seed`: semilla para reproducir fallos.
- `graph`: mapeo nodo → conjunto de vecinos.
- `neighbor_alpha`: factor no negativo de influencia vecinal.

Cada `RoundResult` contiene número de ronda, nodos activos, nodos seleccionados, utilidad de cobertura, vector de asignación y utilidad de asignación. La interpretación exacta del acoplamiento temporal está desarrollada en el análisis teórico.

**Nota de compatibilidad:** el módulo de simulación de esta versión usa identificadores enteros alineados con las filas de marginales. No debe suponerse que acepta directamente identificadores externos arbitrarios.

## 5. Ejecución y lectura de resultados

### Demostración

Desde la raíz:

```bash
python demostracion.py
```

La salida informa selección voraz, ganancias marginales de cobertura por paso, referencia exacta, cociente de utilidades, vector de asignación, marginales extraídas por el heap, unidades asignadas, capacidad disponible, utilidad y resultados por ronda. Los resultados son reproducibles con las semillas fijadas en el programa.

### Pruebas

```bash
python -m unittest discover -s pruebas -v
```

Las pruebas cubren comparación voraz/exacto en casos pequeños, validación de concavidad, capacidad de presupuesto, casos de borde de cardinalidad, presupuesto de la heurística con costos y reproducibilidad de la simulación. Las pruebas específicas de G2 también comprueban cantidades variables de nodos, omisión configurable de referencias exactas y, en G2 V3, presupuestos superiores a la capacidad disponible.

### Benchmark

```bash
python experimentos/benchmark_complejidad.py
```

El benchmark crea entradas sintéticas, mide tiempos y escribe `resultados/tiempos_benchmark.csv` y gráficas PNG si Matplotlib está instalado. Los datos del CSV no deben etiquetarse como resultados del caso docente.

## 6. Trazas que deben conservarse en una entrega

Para una ejecución reproducible se recomienda guardar:

- identificador y hash del archivo de entrada;
- parámetros completos: (N\), (B\), (k\), capacidades (m_i\), tamaño del universo e incidencias;
- selección en orden, ganancia marginal de cada paso y cobertura acumulada;
- asignación final por nodo, marginales extraídas, utilidad y capacidad no utilizada;
- verificaciones de restricciones;
- tiempo de cada fase y unidad de medida;
- versión de Python, sistema operativo, equipo y semilla;
- salida estándar y errores de validación, si los hubo.

El benchmark actual no produce todas estas trazas por instancia docente; sus CSV contienen tiempos de escenarios sintéticos.

## 7. Formato externo del curso: estado y compatibilidad

El repositorio contiene tres JSON de prueba de G2 en `datos/administrados/`, uno por variante. G2 variantes 1 y 2 cuentan con adaptadores y ejecutores documentados en las secciones 4.4 y 4.5. G2 variante 3 cuenta con una implementación cuyos supuestos de interacción están documentados por el equipo. Estos archivos de prueba tampoco deben confundirse con una entrada docente externa de quince nodos denominada `entrada_G2`, cuyo formato no está incorporado.

Para validar una entrada externa adicional se necesita incorporar el archivo original y su especificación: orden de campos, delimitadores, codificación, representación de nodos/conjuntos, presupuesto, capacidades y reglas de validación. No se deben presentar las salidas de los JSON de prueba como resultados de ese archivo externo.

## 8. Errores de entrada y respuesta esperada

| Condición | Comportamiento esperado |
|---|---|
| Presupuesto negativo o no entero | Rechazo con `ValueError` en asignación. |
| Presupuesto mayor que la capacidad total en G2 V3 | Se acepta como cota máxima; se asigna hasta la capacidad disponible. |
| Presupuesto mayor que la capacidad total en `greedy_allocate` | Rechazo con mensaje de capacidad total. |
| Marginal negativa, no finita o creciente | Rechazo; la fila no representa una utilidad cóncava válida. |
| (k<0\) o (k>N\) | Rechazo en selección. |
| Costo ausente o no positivo | Rechazo en cobertura con costos. |
| Probabilidad de fallo fuera de ([0,1]\) | Rechazo en simulación. |
| Grafo o filas marginales incompatibles | La instancia debe corregirse según el contrato de simulación; no se deben inferir correspondencias por posición sin documentarlas. |

## 9. Límites conocidos

- La enumeración exacta es solo una referencia para instancias pequeñas.
- El benchmark es sintético y dependiente del entorno.
- La heurística de cobertura con costos no tiene aquí una garantía formal de (1-1/e\).
- La simulación con externalidades no hereda automáticamente la garantía de Maximum Coverage.
- La compatibilidad con el formato docente y la evidencia de quince nodos quedan pendientes del archivo y especificación oficiales.


## 10. G2 variante 3: interacción en grafo

La implementación se encuentra en `algoritmos/optimizacion_interacciones_grafo.py`. Ejecutar:

```bash
python -m algoritmos.optimizacion_interacciones_grafo
```

El módulo valida los dos escenarios del JSON, construye el grafo no dirigido y comprueba capacidades y tablas de utilidad. Siempre calcula el voraz; la referencia exacta se calcula solo si la cota superior de estados factibles no supera 250 000 por defecto. El umbral se configura con `exact_max_states` o `--exact-max-states`; `0` omite la referencia y `None` solicita la enumeración sin límite. Si se omite, `exact` y `greedy_is_optimal` aparecen como `null`.

**Advertencia académica:** el enunciado y el LEEME describen la influencia entre vecinos, pero no proporcionan las ecuaciones. Por ello, las fórmulas de influencia aditiva y competencia implementadas son supuestos explícitos del equipo, no requisitos oficiales del docente. La definición completa, sus consecuencias, resultados y complejidad están en [modelo_interacciones_grafo.md](modelo_interacciones_grafo.md).

En el escenario aditivo, el modelo es separable y discretamente cóncavo bajo las validaciones realizadas; el voraz de asignación es óptimo para ese modelo. En competencia se descuenta por arista el solapamiento de utilidades de nodos adyacentes; no se atribuye garantía de aproximación al voraz. El presupuesto es un máximo y puede ser mayor que la capacidad total; en ese caso se asigna hasta agotar las capacidades y se reporta el saldo. La enumeración exacta se reserva para instancias pequeñas.

Pruebas específicas:

```bash
python -m unittest discover -s pruebas -p "test_optimizacion_interacciones_grafo.py" -v
```
