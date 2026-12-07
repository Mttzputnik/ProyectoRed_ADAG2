# Análisis matemático y experimental de complejidad

## 1. Propósito

Este documento define cómo evaluar empíricamente G2-V2 y G2-V3. Los experimentos generan instancias sintéticas reproducibles; sus resultados no deben confundirse con resultados oficiales ni con una demostración formal de complejidad.

## 2. G2-V2: rondas y fallas

La campaña varía independientemente:

- (n): cantidad de nodos.
- (T): cantidad de rondas.
- (p_f): proporción de nodos fallidos en cada ronda.

Para cada combinación se ejecuta la optimización conjunta exacta y la heurística secuencial. Se registran utilidad, tiempo mediano, disponibilidad de la referencia exacta y razón de utilidad respecto al óptimo cuando este pudo calcularse.

La cantidad de estados potenciales depende de las capacidades discretas y de las rondas. Como proxy experimental se registra:

[
P_{V2} = T prod_{i=1}^{n}(b_i+1),
]

donde (b_i) es la capacidad del nodo (i). Es una cota/proxy de espacio de asignaciones, no una igualdad con el número de estados efectivamente visitados: las fallas, los cupos y el presupuesto reducen el espacio factible, y la implementación puede retirar del estado nodos que ya no vuelven a estar activos.

## 3. G2-V3: grafo y presupuesto

La campaña varía:

- (n): nodos.
- (d): densidad de aristas respecto al grafo simple completo.
- (B_f): fracción del presupuesto máximo respecto a la capacidad agregada.
- Modelo: aditivo o competencia.

Para un grafo simple no dirigido, el máximo de aristas es (m_{max}=n(n-1)/2). La cantidad de aristas generada se aproxima a (d,m_{max}). Se registran número de aristas, presupuesto, utilidad, tiempo mediano, referencia exacta disponible y razón de utilidad voraz/exacta.

Como proxy de asignaciones factibles se usa el número de vectores enteros (x) que cumplen (0leq x_ileq b_i) y (sum_i x_ileq B), limitado por el umbral de conteo del experimento. Sin capacidades individuales, la cota superior clásica es (inom{B+n}{n}); con capacidades, el conjunto es menor o igual.

## 4. Lectura de resultados

- Comparar tiempos solo entre ejecuciones realizadas en el mismo equipo y condiciones similares.
- Usar la mediana de varias repeticiones para reducir el efecto de fluctuaciones.
- Una razón (f_{voraz}/f_{exacta}) cercana a 1 indica cercanía al óptimo de esa instancia; no demuestra una garantía universal.
- Si `exact_available=false`, no calcular ni inferir una razón de aproximación.
- El proxy teórico facilita interpretar el crecimiento del espacio de búsqueda, pero no reemplaza contar estados visitados ni analizar formalmente el código.

## 5. Contraejemplos y límites de interpretación

Los contraejemplos deben construirse a partir de las hipótesis concretas de cada objetivo:

1. **V2 y decisiones locales:** una decisión temprana de asignación puede consumir presupuesto o cupo que habría sido más valioso en rondas posteriores. Comparar con la referencia conjunta permite detectar esa pérdida en una instancia concreta.
2. **V3 competencia:** la penalización por solapamiento hace que la ganancia marginal de un nodo dependa de las asignaciones de sus vecinos. No se debe transferir automáticamente una garantía de Maximum Coverage al modelo.
3. **Instancias pequeñas:** la coincidencia entre voraz y exacto en pocos casos no demuestra optimalidad general.

No se incluyen tablas de tiempos ficticias. La tabla experimental se genera al ejecutar:

```bash
python -m experimentos.benchmark_complejidad_v2_v3 --repetitions 3 --seed 2026
```

El archivo resultante es `resultados/benchmark_complejidad_v2_v3.csv`.


## 6. Campaña V3 de influencia vecinal ponderada

El módulo `experimentos/benchmark_influencia_vecinal.py` varía tamaño del grafo, densidad, fracción de presupuesto e intensidad de influencia alpha. Para cada instancia usa una semilla derivada de los parámetros y registra tiempo mediano, memoria pico de Python, utilidad, disponibilidad del exacto, razón voraz/exacto y cota superior del espacio de asignaciones. El exacto se omite cuando el proxy supera `exact_limit`.

Comando reproducible:

```bash
python -m experimentos.benchmark_influencia_vecinal --repetitions 5 --seed 2026 --exact-limit 100000
```

La memoria pico medida por `tracemalloc` corresponde a asignaciones rastreadas por Python, no a toda la memoria residente del proceso. La razón respecto al óptimo solo se calcula cuando el exacto finaliza. Los valores son mediciones locales y deben acompañarse del equipo, versión de Python, semilla y repeticiones.


## Perfilado de lotes

El comando `python -m algoritmos.lote_casos` registra tamaño del JSON, duración, llamadas totales/primitivas de funciones Python y memoria pico rastreada con `tracemalloc`. Las llamadas Python son una métrica del intérprete, no un conteo de operaciones del algoritmo; la memoria rastreada tampoco equivale a toda la memoria residente del proceso. La instrumentación altera el tiempo, por lo que sus resultados deben tratarse como diagnóstico y mantenerse separados de los benchmarks sin perfilado.

```bash
python -m algoritmos.lote_casos datos/suministrados --output-dir resultados/lote_suministrados
```


## Campaña de aceptación de segunda entrega G2

`experimentos/benchmark_segunda_entrega.py` mide V2 en (N=10,20,40,80,160), cuatro rondas, (q=0.2), semilla derivada del tamaño y cinco repeticiones por política. Compara gasto uniforme y concentrado y registra utilidad, tiempo mediano y escala del término principal de la cota con (\tau=1).

V3 aditivo y competencia se miden en (N=4,6,8,10,12), con grafos sintéticos reproducibles y presupuesto (B=N). En el aditivo se comparan voraz y referencia exacta; en competencia se comparan voraz, búsqueda local por transferencias y referencia exacta. La escala teórica se calcula desde (N), (M), (B) y el espacio de estados. La referencia exacta se omite si el producto de capacidades supera el límite; si no se calcula, no se inventa una razón de aproximación.

```bash
python -m experimentos.benchmark_segunda_entrega --repetitions 5 --seed 2026
```

El CSV `resultados/benchmark_segunda_entrega_g2.csv` incluye tamaño, aristas, algoritmo, utilidad, mediana, semilla, repeticiones, espacio de estados, escala teórica y disponibilidad del exacto. `experimentos.generar_informe_g2` construye un único informe con los resultados de V1, V2 y ambos modelos V3. Los tiempos son locales y deben compararse en el mismo equipo. V1 mantiene su benchmark de cinco tamaños en `experimentos/benchmark_cobertura_costos.py`.
