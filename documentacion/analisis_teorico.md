# Análisis teórico

Este documento resume los modelos matemáticos y las garantías que aplican a los algoritmos principales. Las garantías se atribuyen únicamente cuando se cumplen sus hipótesis.

## 1. Asignación discreta de presupuesto

Cada nodo (i) dispone de una secuencia finita de ganancias marginales (g_i(1),ldots,g_i(m_i)). La utilidad de asignarle (x_i) unidades es:

[
u_i(x_i)=sum_{j=1}^{x_i}g_i(j),qquad u_i(0)=0.
]

El problema consiste en maximizar:

[
max sum_{i=1}^{N}u_i(x_i)
quad	ext{sujeto a}quad
sum_i x_i=B,quad 0le x_ile m_i,quad x_iinmathbb Z.
]

**Hipótesis:** las marginales son finitas, no negativas y no crecientes. El presupuesto debe satisfacer (0le Blesum_i m_i).

**Algoritmo:** un max-heap mantiene la siguiente marginal disponible de cada nodo. En cada paso se asigna una unidad al nodo con mayor marginal y se incorpora su siguiente marginal, si existe.

**Optimalidad:** las asignaciones válidas corresponden a prefijos de las secuencias marginales. Si una solución no contiene una marginal mayor disponible, se puede intercambiar una unidad asignada con menor ganancia por esa marginal sin disminuir la utilidad. Aplicando el intercambio sucesivamente, se obtiene la solución del heap. Por tanto, bajo las hipótesis anteriores, el algoritmo es óptimo.

**Complejidad:** validar las filas cuesta (O(M)), donde (M=sum_i m_i). La inicialización cuesta (O(N)) y las (B) asignaciones cuestan (O(Blog(N+1))). En total:

[
O(N+M+Blog(N+1))
]

El verificador por fuerza bruta enumera vectores factibles y solo es apropiado para instancias pequeñas.

## 2. Maximum Coverage

Sea (U) un universo finito y (S_isubseteq U) el conjunto asociado a cada nodo. Para una selección (A):

[
f(A)=left|igcup_{iin A}S_iight|.
]

Se busca maximizar (f(A)) con (|A|le k) (o exactamente (k), como completa la implementación). La función es normalizada, no negativa, monótona y submodular: añadir un nodo cubre menos elementos nuevos cuanto mayor sea el conjunto ya seleccionado.

El voraz escoge en cada iteración el nodo con mayor ganancia marginal. Para Maximum Coverage monótono submodular con restricción de cardinalidad:

[
f(A_{	ext{greedy}})ge (1-1/e)f(A^*)approx0.632f(A^*).
]

La cota corresponde a esta formulación; no debe trasladarse sin demostración a variantes con costos o interacciones.

**Complejidad:** hasta (k) iteraciones y (N) candidatos por iteración, es decir, (O(Nk)) evaluaciones marginales. El costo de cada evaluación depende del tamaño de los conjuntos. La referencia exacta enumera (inom Nk) subconjuntos y es exponencial.

## 3. NP-dureza de Maximum Coverage

Consideramos la versión de decisión: dados (U), los conjuntos (S_1,ldots,S_N), un límite (k) y un umbral (q), decidir si existe una selección de a lo sumo (k) conjuntos cuya unión tenga tamaño al menos (q).

La transformación a selección de nodos crea un nodo por conjunto y conserva exactamente sus elementos, el límite (k) y el umbral (q). Una selección factible en el problema original corresponde a los nodos homónimos en el transformado, y viceversa. La utilidad es la misma cardinalidad de la unión. La transformación conserva la respuesta y requiere tiempo lineal en la representación explícita de los conjuntos. Como Maximum Coverage de decisión es NP-completo, la decisión de selección de nodos es NP-difícil (y pertenece a NP porque una selección puede verificarse en tiempo polinomial).

## 4. Variante con costos (G2-V1)

Cada nodo tiene costo positivo (c_i) y el subconjunto seleccionado debe satisfacer:

[
sum_{iin A}c_ile C.
]

El proyecto implementa un voraz por razón ganancia marginal/costo, además de los algoritmos A y B y una referencia exacta para instancias pequeñas. Son estrategias implementadas para la variante presupuestada. **No se atribuye aquí una garantía automática de (1-1/e)**: la garantía de cardinalidad no cubre por sí sola restricciones de costos, y una garantía presupuestada requiere el algoritmo y las hipótesis precisas.

## 5. Simulación por rondas

La simulación ejecuta (T) rondas. Cada nodo falla de manera independiente con probabilidad (p); los nodos que fallan se excluyen de la selección en esa ronda. Se aplica selección de cobertura voraz con cupo (k) y luego se distribuye el presupuesto disponible.

La asignación de una ronda puede modificar las ganancias marginales de los vecinos en la ronda siguiente mediante el factor de influencia configurado. La semilla permite reproducir el escenario aleatorio. El acoplamiento entre nodos y rondas implica que la garantía clásica de Maximum Coverage no se extiende automáticamente a la utilidad temporal conjunta.

## 6. G2-V2: optimización exacta con fallas

El ejecutor de G2-V2 interpreta el presupuesto como un total compartido durante las rondas y la capacidad por nodo como límite acumulado. Los nodos declarados como fallidos en una ronda no reciben asignación en ella. La búsqueda considera distribuciones factibles y conserva el mejor resultado para cada estado acumulado.

La referencia exacta puede crecer con el producto de las capacidades y el número de rondas. Por eso la implementación aplica límites configurables de estados y transiciones. Si se alcanza un límite, se informa el problema en vez de presentar una solución exacta parcial.

La heurística secuencial es una alternativa comparativa; no debe confundirse con el resultado del optimizador exacto.

## 7. G2-V3: interacciones en grafos

La formulación de G2-V3 está documentada en [modelo_interacciones_grafo.md](modelo_interacciones_grafo.md). El enunciado describe escenarios aditivo y de competencia, pero no especifica ecuaciones suficientes para reconstruir las funciones objetivo. Por esa razón, las ecuaciones implementadas son supuestos explícitos del equipo.

En el escenario aditivo, el modelo propuesto se separa por nodos y mantiene marginales discretamente cóncavas bajo las validaciones, por lo que el reparto voraz es óptimo para ese modelo. En competencia se penalizan contribuciones solapadas entre nodos adyacentes; no se afirma optimalidad ni razón de aproximación para el voraz. La enumeración exacta es una referencia para instancias pequeñas.

## 8. Interpretación de los experimentos

Los benchmarks generan instancias sintéticas con semillas explícitas y registran tiempos y métricas de cada ejecución. Los tiempos dependen del equipo y del entorno; no son una demostración de una cota asintótica ni resultados de una red real.

Para reportar resultados se debe indicar tamaño de entrada, parámetros, semilla, número de repeticiones, versión de Python y unidad de tiempo. Los resultados de benchmarks sintéticos deben distinguirse de los resultados de casos JSON administrados.
