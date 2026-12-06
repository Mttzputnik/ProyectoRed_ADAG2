# Análisis teórico

Este documento distingue las garantías demostradas para cada formulación. Los resultados empíricos, los supuestos del equipo y las garantías teóricas se presentan por separado.

## 1. Asignación discreta separable

Cada nodo (i) dispone de marginales no negativas y no crecientes (g_i(1),\ldots,g_i(m_i)). La utilidad es

\[
u_i(x_i)=\sum_{j=1}^{x_i}g_i(j),\qquad u_i(0)=0.
\]

Se maximiza \(\sum_i u_i(x_i)\), sujeto a \(\sum_i x_i=B\), \(0\le x_i\le m_i\) y \(x_i\in\mathbb Z\). El max-heap selecciona en cada paso la mayor marginal disponible. Por el carácter de prefijo de las marginales y un argumento de intercambio, el algoritmo es óptimo bajo las hipótesis indicadas.

Validar las marginales cuesta \(O(M)\), donde \(M=\sum_i m_i\). La inicialización cuesta \(O(N)\) y las \(B\) asignaciones cuestan \(O(B\log(N+1))\).

## 2. Maximum Coverage

Para universo finito \(U\) y conjuntos \(S_i\subseteq U\), la cobertura de una selección \(A\) es

\[
f(A)=\left|\bigcup_{i\in A}S_i\right|.
\]

La función es normalizada, no negativa, monótona y submodular. Bajo restricción de cardinalidad \(|A|\le k\), el greedy de máxima ganancia marginal alcanza

\[
f(A_{greedy})\ge (1-1/e)f(A^*)\approx0.632f(A^*).
\]

Esta garantía no se traslada automáticamente a restricciones de costos ni a modelos con interacciones.

## 3. NP-dureza

La versión de decisión de Maximum Coverage es NP-completa. La transformación a selección de nodos crea un nodo por conjunto y conserva elementos, cardinalidad y umbral; por tanto conserva la respuesta. La decisión correspondiente es NP-difícil y pertenece a NP porque una selección se verifica en tiempo polinomial.

## 4. G2-V1: costos de participación

La selección debe respetar \(\sum_{i\in A}c_i\le C\). El proyecto compara voraz por razón, algoritmos A/B y referencia exacta para instancias pequeñas. No se atribuye automáticamente la garantía de Maximum Coverage por cardinalidad a esta formulación presupuestada.

## 5. G2-V2: rondas y fallas

La formulación implementada usa presupuesto compartido entre rondas y capacidades acumuladas por nodo. Los nodos fallidos no reciben asignación en la ronda correspondiente. La optimización exacta aplica límites de estados y transiciones; la heurística secuencial es una alternativa comparativa, no un resultado exacto.

El acoplamiento temporal impide extender sin demostración la garantía clásica de Maximum Coverage a la utilidad conjunta de todas las rondas.

## 6. G2-V3: escenarios aditivo y competencia

Los modelos aditivo y competencia se mantienen como contratos independientes con sus parámetros y objetivos propios. Las ecuaciones implementadas son supuestos explícitos del equipo cuando la especificación externa no determina una fórmula completa. En consecuencia, no se atribuye a la competencia una razón de aproximación no demostrada.

## 7. G2-V3 adicional: influencia vecinal ponderada

El contrato `variante_3_vecinal` define

\[
y_i=x_i+\alpha\sum_{j\in N(i)}w_{ij}x_j,\qquad
F(\mathbf{x})=\sum_i a_i\log(1+y_i).
\]

Con \(a_i>0\), \(w_{ij}\ge0\), \(\alpha\ge0\) y restricciones de capacidad y presupuesto, cada término es creciente y cóncavo como composición de log con una función afín no negativa. La función satisface diminishing returns en la retícula entera. Para esta formulación, el greedy de unidades bajo presupuesto uniforme y capacidades individuales dispone de la garantía \(1-1/e\) de maximización monótona DR-submodular. Esta afirmación no cubre los escenarios de competencia ni costos arbitrarios.

La búsqueda local acepta transferencias de una unidad que mejoran estrictamente el objetivo. Termina en un óptimo local respecto a ese vecindario, no necesariamente global. El exacto por enumeración sí obtiene el óptimo global si completa la exploración; de lo contrario informa que el límite se excedió.

### Relajación continua y Frank-Wolfe

Se relaja \(x_i\in\mathbb Z\) a \(z_i\in\mathbb R\) manteniendo \(0\le z_i\le c_i\) y \(\sum_i z_i\le B\). La función logarítmica es cóncava, por lo que cada plano tangente domina globalmente al objetivo:

\[
F(\mathbf{z})\le F(\mathbf{x})+
\nabla F(\mathbf{x})^T(\mathbf{z}-\mathbf{x}).
\]

Maximizar ese plano sobre el politopo factible es un problema lineal y produce una cota superior válida del óptimo continuo y del entero. El módulo Frank-Wolfe mejora iterativamente el punto de tangencia y conserva la menor cota encontrada. El gap dual registrado es el gap del oráculo lineal de Frank-Wolfe; la parada por tolerancia es aproximada y no debe presentarse como una prueba de convergencia exacta si se alcanza el máximo de iteraciones.

La relajación usa específicamente \(g(y)=\log(1+y)\). No acepta silenciosamente una función cóncava arbitraria.

## 8. Extensión experimental vecinal multirronda

El contrato `variante_3_vecinal_multirronda` resuelve cada ronda sobre el subgrafo activo, genera fallas reproducibles mediante semilla y consume capacidades acumuladas. Es una extensión experimental nueva; no reemplaza G2-V2 ni demuestra equivalencia con la simulación existente. Sus resultados deben analizarse como un modelo separado.

## 9. Complejidad y experimentación

Las referencias exactas crecen combinatoriamente. Los benchmarks registran tamaño, densidad, presupuesto, semilla, repeticiones, tiempos medianos, reevaluaciones y, cuando se puede calcular, calidad frente al exacto. Los ajustes de regresión son descriptivos de la campaña observada, no pruebas de cotas asintóticas.

Los datos de `datos/sinteticos/` son instancias sintéticas generadas con semillas registradas. No son mediciones de una red real. Para reproducir el banco:

```bash
python -m experimentos.generar_datos_vecinales
python -m experimentos.benchmark_vecinal_ampliado --repetitions 3 --seed 2026
```


## 10. Modelo tabulado aditivo/competencia

El contrato `variante_3_vecinal_tabla` conserva dos subcasos independientes. En el aditivo, la utilidad propuesta es `sum_i u_i(x_i) + gamma * sum_i sum_{j vecino de i} h(x_j)`. Al reordenar la doble suma, se obtiene una función separable `sum_j [u_j(x_j) + gamma * grado(j) * h(x_j)]`. Si las tablas son crecientes y cóncavas, el greedy de marginales es óptimo por el argumento de intercambio de la asignación separable.

En competencia, la entrada efectiva es `y_i = max(0, x_i - gamma * sum_{j vecino de i} x_j)` y la utilidad es `sum_i u_i(y_i)`. Las ganancias marginales pueden aumentar tras una asignación vecina; por ello se recalculan todos los candidatos y no se usa lazy greedy. El algoritmo voraz se detiene si ninguna unidad tiene ganancia positiva. El exacto enumera repartos con presupuesto **a lo sumo** B porque usar todo el presupuesto puede reducir la utilidad. No se atribuye garantía de aproximación al greedy de competencia.

Ambos subcasos son hipótesis de modelado tabuladas, documentadas como tales y separadas del modelo logarítmico ponderado. La interpolación entre entradas de tabla es lineal y el valor se mantiene constante tras el último punto.


## 11. Interpretación de métricas de ejecución

El proyecto distingue tres niveles de análisis:

1. **Complejidad teórica:** se expresa mediante el crecimiento asintótico del algoritmo bajo las hipótesis de su modelo.
2. **Benchmark empírico:** mide tiempos y otras magnitudes en instancias controladas, con repeticiones y semillas registradas.
3. **Perfilado de lotes:** registra llamadas de funciones Python, memoria rastreada y duración por archivo para diagnosticar ejecuciones reales.

Las llamadas de funciones Python observadas por `cProfile` no equivalen a operaciones elementales del análisis asintótico. Del mismo modo, `tracemalloc` observa asignaciones rastreadas por Python y no necesariamente toda la memoria residente del proceso. Ninguna de estas métricas, por sí sola, demuestra una cota de complejidad ni una garantía de aproximación.
