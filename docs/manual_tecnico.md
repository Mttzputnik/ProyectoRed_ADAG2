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
main.py
  ├── src/instances.py     genera cobertura, marginales y grafo sintéticos
  ├── src/selection.py     selecciona nodos por cobertura
  ├── src/allocation.py    reparte el presupuesto entre nodos seleccionados
  ├── src/simulation.py    coordina rondas, fallos y efectos de vecindad
  ├── src/g2.py            adapta y resuelve G2 variante 1
  └── src/g2_variant2.py   optimiza G2 variante 2 con programación dinámica

experiments/benchmark.py   mide tiempos en instancias sintéticas
tests/test_algorithms.py   verifica contratos y propiedades básicas
docs/analisis_teorico.md   formalización, pruebas y complejidad
docs/manual_tecnico.md    manual técnico y operativo
```

### Flujo de ejecución principal

1. `main.py` crea los conjuntos de cobertura y las listas de ganancias marginales.
2. `greedy_max_coverage` devuelve los identificadores seleccionados, la cobertura y la ganancia marginal aportada en cada paso.
3. Se extraen las filas marginales de los nodos seleccionados y `greedy_allocate` distribuye exactamente el presupuesto solicitado.
4. `exact_max_coverage` calcula una referencia óptima por enumeración para la instancia pequeña de demostración.
5. `run_rounds` simula fallos, vuelve a seleccionar nodos y reparte el presupuesto en cada ronda.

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

El adaptador se encuentra en `src/g2.py`. Ejecutar desde la raíz:

```bash
python -m src.g2
```

También admite una ruta explícita:

```bash
python -m src.g2 data/segundaEntrega/g2/variante_1.json
```

El cargador valida el identificador del caso, la variante, el presupuesto entero no negativo, el número declarado de nodos, la unicidad de identificadores, los costos enteros positivos y las listas de cobertura.

El modelo es Maximum Coverage con costos: cada nodo tiene un costo de participación y se puede seleccionar un subconjunto cuyo costo total no supere W, maximizando la cantidad de elementos distintos cubiertos. La solución principal usa `greedy_budgeted_coverage`, ordenada de forma determinista ante empates. Como el conjunto de datos es pequeño, el adaptador también enumera subconjuntos factibles y reporta el óptimo exacto como referencia; esa enumeración no se debe escalar a instancias grandes.

La salida JSON incluye selección voraz, costo consumido, cobertura, ganancias marginales, presupuesto restante, traza por paso y resultado exacto de referencia. La traza permite verificar que el costo acumulado nunca supera W.

### 4.5 G2 variante 2: rondas con fallas y selección conjunta

El adaptador se encuentra en `src/g2_variant2.py`. Ejecutar desde la raíz:

```bash
python -m src.g2_variant2
```

También admite una ruta JSON explícita:

```bash
python -m src.g2_variant2 data/segundaEntrega/g2/variante_2.json
```

El modelo implementado interpreta `presupuesto_ruido_B` como presupuesto total disponible para las tres rondas y `presupuesto_total_nodo` como capacidad acumulada de cada nodo durante toda la ejecución. La tabla `utilidad[x]` representa la utilidad total del nodo cuando ha recibido `x` unidades acumuladas; por ello, la utilidad de cada nodo se contabiliza una sola vez al final.

En cada ronda solo pueden recibir unidades los nodos que no aparecen en `fallas.por_ronda`. Como máximo `cupo_participantes_por_ronda_k` nodos pueden recibir una asignación positiva. El presupuesto no utilizado queda disponible en las rondas siguientes.

La selección de participantes y el reparto se optimizan conjuntamente mediante programación dinámica exacta: se consideran las distribuciones factibles por ronda y se conserva el mejor resultado futuro para cada vector de asignaciones acumuladas. El método es apropiado para estos datos pequeños; el número de estados crece con el producto de las capacidades de los nodos. No es un algoritmo pensado para escalar a cientos de nodos o grandes presupuestos.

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
python main.py
```

La salida informa selección voraz, ganancias marginales de cobertura por paso, referencia exacta, cociente de utilidades, vector de asignación, marginales extraídas por el heap, unidades asignadas, capacidad disponible, utilidad y resultados por ronda. Los resultados son reproducibles con las semillas fijadas en el programa.

### Pruebas

```bash
python -m unittest discover -s tests -v
```

Las pruebas cubren comparación voraz/exacto en casos pequeños, validación de concavidad, capacidad de presupuesto, casos de borde de cardinalidad, presupuesto de la heurística con costos y reproducibilidad de la simulación.

### Benchmark

```bash
python experiments/benchmark.py
```

El benchmark crea entradas sintéticas, mide tiempos y escribe `results/benchmark.csv` y gráficas PNG si Matplotlib está instalado. Los datos del CSV no deben etiquetarse como resultados del caso docente.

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

El repositorio contiene ahora los siete JSON de prueba de `data/segundaEntrega/`. G2 variantes 1 y 2 ya disponen de adaptadores y ejecutores documentados en las secciones 4.4 y 4.5. G2 variante 3 cuenta con una implementación inicial basada en supuestos documentados por el equipo; G3 variante 1 cuenta con un adaptador basado en un modelo propuesto y documentado por el equipo; G3 variante 2 cuenta con un adaptador de presupuesto conjunto; G3 variante 3 cuenta con un modelo de aceleración de caminos paralelos; G3 variante 4 todavía requiere su algoritmo específico. La presencia de sus JSON no significa que ya estén resueltas. Estos archivos de prueba tampoco deben confundirse con una entrada docente externa de quince nodos denominada `entrada_G2`, cuyo formato no está incorporado.

Para validar una entrada externa adicional se necesita incorporar el archivo original y su especificación: orden de campos, delimitadores, codificación, representación de nodos/conjuntos, presupuesto, capacidades y reglas de validación. No se deben presentar las salidas de los JSON de prueba como resultados de ese archivo externo.

## 8. Errores de entrada y respuesta esperada

| Condición | Comportamiento esperado |
|---|---|
| Presupuesto negativo o no entero | Rechazo con `ValueError` en asignación. |
| Presupuesto mayor que la capacidad total | Rechazo con mensaje de capacidad total. |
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

La implementación se encuentra en `src/g2_variant3.py`. Ejecutar:

```bash
python -m src.g2_variant3
```

El módulo valida los dos escenarios del JSON, construye el grafo no dirigido, comprueba capacidades y tablas de utilidad, y compara un voraz con una enumeración exacta.

**Advertencia académica:** el enunciado y el LEEME describen la influencia entre vecinos, pero no proporcionan las ecuaciones. Por ello, las fórmulas de influencia aditiva y competencia implementadas son supuestos explícitos del equipo, no requisitos oficiales del docente. La definición completa, sus consecuencias, resultados y complejidad están en [g2_variante_3_modelo.md](g2_variante_3_modelo.md).

En el escenario aditivo, el modelo es separable y discretamente cóncavo bajo las validaciones realizadas; el voraz de asignación es óptimo para ese modelo. En competencia se descuenta por arista el solapamiento de utilidades de nodos adyacentes; no se atribuye garantía de aproximación al voraz. La enumeración exacta se reserva para instancias pequeñas.

Pruebas específicas:

```bash
python -m unittest discover -s tests -p "test_g2_variant3.py" -v
```


## 11. G3 variante 1: auditoría ponderada por costo

El adaptador está en `src/g3_variant1.py`. Ejecutar:

```bash
python -m src.g3_variant1
```

Para indicar otra entrada:

```bash
python -m src.g3_variant1 ruta/al/archivo.json
```

El cargador valida la cantidad e identificadores de etapas y riesgos, las importancias positivas y finitas, los costos enteros positivos y las referencias de riesgos cubiertos. Conforme al LEEME, no utiliza duración ni flujo y no interpreta `variaciones_auditoria` como auditorías adicionales.

La formalización adoptada es Weighted Set Cover: minimizar el costo de auditorías seleccionadas sujeto a cubrir todas las categorías de riesgo. El algoritmo voraz elige la mayor importancia nueva cubierta por unidad de costo; una enumeración exacta calcula el costo óptimo para instancias pequeñas. La salida contiene ambas soluciones y la traza de cobertura del voraz.

**Supuesto académico:** el JSON de G3-V1 no incluye un presupuesto máximo de auditoría ni define explícitamente que todos los riesgos deban cubrirse. Por ello, el objetivo de cobertura completa con costo mínimo es una propuesta del equipo. Consultar [g3_variante_1_modelo.md](g3_variante_1_modelo.md) antes de presentar las ecuaciones como especificación oficial.

Pruebas específicas:

```bash
python -m unittest discover -s tests -p "test_g3_variant1.py" -v
```


## 12. G3 variante 2: presupuesto conjunto

El adaptador se encuentra en `src/g3_variant2.py`. Ejecutar:

```bash
python -m src.g3_variant2
python -m src.g3_variant2 ruta/al/archivo.json
python -m unittest discover -s tests -p "test_g3_variant2.py" -v
```

La variante utiliza un presupuesto compartido para auditar y acelerar. La primera fase selecciona auditorías que cubren todas las categorías de riesgo; se comparan un voraz por nueva cobertura/costo y una enumeración exacta de costo mínimo. La segunda fase descuenta el costo de auditoría y resuelve una mochila 0/1 para maximizar la reducción total de tiempo con el saldo disponible.

El módulo valida los identificadores y cantidades de etapas/riesgos, costos, reducciones, referencias de cobertura, cobertura alcanzable y que el flujo sea la cadena indicada por el LEEME. La salida JSON presenta ambos planes, costos de auditoría, aceleraciones, reducción total y presupuesto restante.

**Supuesto académico:** se exige cubrir todos los riesgos; la reducción total es la suma de las reducciones de las etapas aceleradas; una etapa puede auditarse y acelerarse; y no se modelan restricciones adicionales de precedencia o incompatibilidad. El documento [g3_variante_2_modelo.md](g3_variante_2_modelo.md) desarrolla la formulación y los resultados. No presentar estas ecuaciones como oficiales sin confirmación del docente.


## 13. G3 variante 3: aceleración de un proyecto paralelo

El adaptador está en `src/g3_variant3.py`. Ejecutar desde la raíz:

```bash
python -m src.g3_variant3
python -m src.g3_variant3 data/segundaEntrega/g3/variante_3.json
python -m unittest discover -s tests -p "test_g3_variant3.py" -v
```

El LEEME describe tres ramas sin cruces: E01→E02→E03→E04→E10, E01→E05→E06→E07→E10 y E01→E08→E09→E10. La auditoría del archivo no se utiliza. El módulo valida el presupuesto, etapas, costos, duraciones, reducciones y estructura del grafo. Calcula los caminos fuente-destino y exige que las ramas solo compartan inicio y final.

La solución voraz recalcula la reducción marginal de la duración del camino crítico por unidad de costo. La solución exacta enumera los subconjuntos de aceleraciones que caben en el presupuesto y minimiza el makespan. La salida incluye etapas aceleradas, costo, duración por rama, duración del proyecto y presupuesto restante.

**Supuesto académico:** se interpreta la duración del proyecto como el máximo de las duraciones de los caminos paralelos; cada reducción se aplica de manera independiente a la duración de su etapa. El JSON/LEEME no explicita esa función objetivo. La formulación, resultados de referencia y limitaciones están en [g3_variante_3_modelo.md](g3_variante_3_modelo.md). Confirmar esta interpretación con el docente antes de presentarla como especificación oficial.
