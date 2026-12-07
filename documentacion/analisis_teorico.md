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


## G2-V1: cobertura máxima con costos y garantía de Khuller–Moss–Naor

Sean (N) candidatos, universo (U), conjuntos (S_i\subseteq U), costos positivos (c_i) y presupuesto (C). La función (f(A)=|\cup_{i\in A}S_i|) es normalizada, monótona y submodular. El algoritmo A compara greedy por ganancia marginal/costo con el mejor singleton factible y devuelve el de mayor cobertura. Bajo las hipótesis de Budgeted Maximum Coverage, Khuller, Moss y Naor (1999) garantizan (f(A)\ge \frac12(1-1/e)f(A^*)). La comparación con el mejor singleton es esencial; el greedy por razón aislado no hereda automáticamente esta cota. Referencia: S. Khuller, A. Moss y J. S. Naor, “The Budgeted Maximum Coverage Problem”, Information Processing Letters 70(1), 1999, 39–45.

Sea (\tau) el costo máximo de evaluar una ganancia marginal de cobertura. El greedy por razón realiza hasta (N) iteraciones y examina hasta (N) candidatos por iteración: (T_A=O(N^2\tau)). El mejor singleton cuesta (O(N\tau)), sin cambiar el orden. El algoritmo B enumera (O(N^3)) semillas de tamaño hasta tres y completa cada una con greedy de (O(N^2\tau)): cota conservadora (O(N^5\tau)), además de su límite de semillas. El exacto enumera subconjuntos y tiene costo exponencial (O(2^N N\tau)).

## G2-V2: políticas de gasto y fallas

En cada ronda (t\in\{1,\ldots,T\}), cada nodo falla independientemente con probabilidad (q). Se excluyen los fallidos, se eligen hasta (k) nodos activos mediante cobertura máxima y se asigna presupuesto con marginales cóncavas usando max-heap.

La política uniforme programa (b_t=\lfloor B/T\rfloor). La concentrada programa (b_t) proporcional a (T-t+1), con redondeo por mayores residuos para sumar exactamente (B). En ambas, el remanente no gastado se transfiere a la ronda siguiente. El residuo (B-T\lfloor B/T\rfloor) uniforme queda sin programar y se informa como presupuesto restante.

Sea (\tau) el costo de una evaluación marginal. En cada ronda, greedy de cobertura cuesta (O(Nk\tau)), filtrar nodos y preparar la asignación cuesta (O(N)), y repartir (b'_t) unidades con heap cuesta (O(b'_t\log(N+1))). Sumando rondas:
[
T_{V2}=O(T(Nk\tau+N)+B\log(N+1)).
]
Esta cota es más ajustada que la solicitada (O(T(Nk\tau+N+B\log N))), que también la acota. Generar fallas cuesta (O(TN)) y queda absorbido por (O(TN)). No se afirma que una política domine universalmente a la otra.

## G2-V3: optimalidad aditiva y heurística de competencia

El modelo aditivo implementado satisface (F(x)=\sum_i u_i(x_i)+\gamma\sum_{(i,j)\in E}(h(x_i)+h(x_j))=\sum_i[u_i(x_i)+\gamma\deg(i)h(x_i)]). Es separable. Si (u_i) y (h) son discretamente cóncavas y no decrecientes, las marginales (\Delta_i(r)=u_i(r)-u_i(r-1)+\gamma\deg(i)(h(r)-h(r-1))) son no crecientes. El greedy que asigna la mayor marginal disponible es óptimo por el argumento de intercambio de la Parte 1. La prueba vale para el modelo aditivo declarado, no para interacciones arbitrarias.

En competencia, el control oficial usa dos nodos adyacentes, (\gamma=1), (B=2), (u_A=(0,6,7)), (u_B=(0,5,9)). El voraz da ((2,0)), utilidad 7; el exacto da ((0,2)), utilidad 9. La heurística implementada parte del voraz y explora transferencias de bloques de una o más unidades entre pares de nodos, aceptando la mejor mejora estricta. En el control transfiere dos unidades de A a B y alcanza 9. No se atribuye garantía de aproximación universal.

Una evaluación directa del objetivo cuesta (O(N+M)). Una iteración explora (O(N^2B)) transferencias. Con (I\le BN^2) iteraciones, la cota conservadora con reevaluación completa es (O(I N^2B(N+M))=O(B^2N^4(N+M))).
