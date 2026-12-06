# Análisis teórico — Proyecto Red

Este documento formaliza los contratos que implementan `algoritmos/asignacion_presupuesto.py` y `algoritmos/seleccion_cobertura.py`. Se distingue el modelo matemático, la representación finita usada por el programa y las garantías que realmente se aplican a cada variante.

## 1. Reparto discreto de presupuesto

### 1.1 Instancia y representación

Sea (V=\{1,\ldots,N\}) el conjunto de nodos. Para cada nodo (i\), la entrada contiene una lista finita de ganancias marginales:

\[
G_i=(g_i(1),\ldots,g_i(m_i)).
\]

La longitud (m_i\) es la capacidad individual del nodo y puede variar entre nodos. Definimos la capacidad total:

\[
M=\sum_{i=1}^{N}m_i.
\]

La representación en memoria es una secuencia de (N\) filas; la fila (i\) contiene exactamente (m_i\) números reales finitos. El tamaño de la entrada, contando marginales, es (O(N+M)\), sin contar el número de bits requerido para codificar cada número.

### 1.2 Hipótesis

La instancia es válida cuando:

1. (N\) es un entero no negativo y cada (m_i\) es finito.
2. (g_i(j)\in\mathbb{R}\), es finita y (g_i(j)\geq 0\).
3. Las marginales son no crecientes: (g_i(j+1)\leq g_i(j)\), para (1\leq j<m_i\).
4. El presupuesto (B\) es entero no negativo y satisface la condición de factibilidad
   \[
   0\leq B\leq M=\sum_i m_i.
   \]

La tercera condición expresa concavidad discreta de la utilidad. La cuarta no es opcional: sin ella no existe una asignación que use exactamente (B\) unidades respetando las longitudes de las listas.

### 1.3 Objetivo y solución

Para cada nodo se define:

\[
u_i(x_i)=\sum_{j=1}^{x_i}g_i(j),\qquad u_i(0)=0.
\]

El problema es:

\[
\begin{aligned}
\max\quad &\sum_{i=1}^{N}u_i(x_i)\\
\text{sujeto a}\quad &\sum_{i=1}^{N}x_i=B,\\
&x_i\in\mathbb{Z},\quad 0\leq x_i\leq m_i\quad(i=1,\ldots,N).
\end{aligned}
\]

La salida es el vector (x=(x_1,\ldots,x_N)\), su utilidad y, en la implementación, la secuencia de marginales extraídas. En particular, (sum_i x_i=B\).

**Casos de borde.** Si (B=0\), la solución es el vector cero y utilidad cero. Si (B=M\), cada nodo recibe su capacidad (m_i\). Si (N=0\), solo es factible (B=0\). Una fila vacía representa un nodo sin capacidad. Si (B>M\), la entrada es infactible y `greedy_allocate` lanza `ValueError`.

### 1.4 Algoritmo y optimalidad

El algoritmo mantiene en un max-heap la siguiente marginal disponible de cada nodo. Inicialmente inserta (g_i(1)\) para cada fila no vacía. En cada iteración extrae la mayor marginal, incrementa (x_i\) para el nodo correspondiente e inserta (g_i(x_i+1)\), si existe. Se realizan exactamente (B\) extracciones.

**Prueba por intercambio.** Una asignación (x\) selecciona en cada nodo un prefijo de su lista marginal. Supóngase que una asignación factible no contiene una de las mayores marginales que podría recibir respetando los prefijos. Sea (i\) un nodo al que se asigna una unidad y (j\) un nodo cuya siguiente unidad factible tiene marginal mayor. Si la unidad de (i\) es la última de su prefijo, retirarla reduce su contribución en (g_i(x_i)\); añadir la siguiente unidad a (j\) aumenta la contribución en (g_j(x_j+1)\). Por la elección de una marginal mayor, el intercambio no reduce la utilidad. Repetir el intercambio transforma una solución óptima en otra que contiene la marginal elegida por el heap. Aplicado inductivamente a las (B\) iteraciones, el algoritmo obtiene una solución óptima. La condición de marginales no crecientes garantiza que cada prefijo representa una asignación válida y que las prioridades futuras de un nodo no superan la marginal que acaba de extraerse.

### 1.5 Complejidad y validación

La validación recorre las (M\) marginales una vez. La inicialización del heap cuesta (O(N)\). Cada una de las (B\) unidades requiere una extracción y, salvo que se agote la fila, una inserción; el heap tiene como máximo (N\) elementos. Por tanto:

\[
T(N,M,B)=O(N+M+B\log(N+1)),\qquad S(N)=O(N).
\]

El término (O(M)\) corresponde a comprobar finitud, no negatividad y concavidad de los datos. Una vez validada la entrada, el núcleo de reparto cuesta (O(N+B\log(N+1))\). La cota suele abreviarse como (O(N+B\log N)\) para (N\geq2\).

El verificador `brute_force_allocate` enumera como máximo \(\prod_i(m_i+1)\) vectores candidatos y calcula cuáles suman (B\); es una referencia exacta para instancias pequeñas, no un algoritmo escalable.

## 2. Selección de nodos: Maximum Coverage

### 2.1 Instancia y representación

Sea (V=\{1,\ldots,N\}\) el conjunto de nodos y sea (U\) un universo finito de elementos. Cada nodo (i\) está asociado a un subconjunto (S_i\subseteq U\). La entrada se representa mediante un mapeo nodo → conjunto; el número de incidencias es:

\[
I=\sum_{i=1}^{N}|S_i|.
\]

El tamaño de la representación explícita es (O(N+|U|+I)\), si se incluye la enumeración del universo. No se exige que todos los elementos de (U\) aparezcan en algún conjunto. Los conjuntos pueden ser vacíos o solaparse.

### 2.2 Función objetivo y restricciones

Para (A\subseteq V\), definimos:

\[
f(A)=\left|\bigcup_{i\in A}S_i\right|,\qquad f(\varnothing)=0.
\]

La versión de cardinalidad *a lo sumo* (k\) es:

\[
\max\{f(A):A\subseteq V,\ |A|\leq k\}.
\]

La versión *exactamente* (k\), que utiliza la implementación actual, es:

\[
\max\{f(A):A\subseteq V,\ |A|=k\}.
\]

El contrato exige (k\) entero y (0\leq k\leq N\). La salida de `greedy_max_coverage` y `exact_max_coverage` contiene exactamente (k\) identificadores distintos. Para la versión “a lo sumo (k\)” puede detenerse el algoritmo cuando la ganancia marginal sea cero; la versión exactamente (k\) puede completar con nodos de ganancia cero.

### 2.3 Condiciones de borde

- (k=0\): la única solución es el conjunto vacío y su utilidad es cero.
- (k=N\): la solución exactamente (k\) incluye todos los nodos.
- (S_i=\varnothing\): el nodo no aporta cobertura, pero puede aparecer en una solución exactamente (k\).
- (U=\varnothing\) o todos los conjuntos vacíos: toda solución factible tiene utilidad cero.
- Los conjuntos solapados se cuentan una sola vez en la unión.
- Si (k<0\) o (k>N\), la implementación rechaza la entrada.

Como (f\) es monótona no decreciente, las versiones exactamente (k\) y a lo sumo (k\) tienen el mismo valor óptimo cuando (0\leq k\leq N\): cualquier conjunto de tamaño menor que (k\) puede completarse con nodos distintos hasta alcanzar tamaño (k\), sin disminuir la unión. Esto no significa que sus conjuntos de soluciones factibles sean idénticos.

### 2.4 Monotonicidad y submodularidad

Para (A\subseteq B\subseteq V\) y (v\notin B\):

\[
f(A\cup\{v\})-f(A)
=|S_v\setminus\bigcup_{i\in A}S_i|
\]

y

\[
f(B\cup\{v\})-f(B)
=|S_v\setminus\bigcup_{i\in B}S_i|.
\]

Como (\bigcup_{i\in A}S_i\subseteq\bigcup_{i\in B}S_i\), se obtiene:

\[
f(A\cup\{v\})-f(A)\geq
f(B\cup\{v\})-f(B).
\]

Por tanto, (f\) es submodular. Además, (f\) es no negativa, normalizada ((f(\varnothing)=0\)) y monótona.

### 2.5 Algoritmos, garantías y complejidad

El voraz elige en cada paso el nodo no seleccionado que maximiza la cantidad de elementos nuevos. Para Maximum Coverage monótono submodular con restricción de cardinalidad, el algoritmo voraz de (k\) pasos satisface:

\[
f(A_{greedy})\geq(1-1/e)f(A^*)\approx0.632f(A^*).
\]

La garantía se refiere al problema de cardinalidad sin costos adicionales ni acoplamientos entre decisiones. No se atribuye automáticamente a `greedy_budgeted_coverage` ni a la simulación con externalidades.

En esta implementación se hacen hasta (k\) iteraciones y se evalúan hasta (N\) candidatos por iteración: (O(Nk)\) evaluaciones marginales. Cada evaluación calcula una diferencia de conjuntos; con representación hash explícita, el costo depende de las incidencias visitadas. Una cota conservadora para el trabajo de conjuntos es (O(kI)\) bajo operaciones esperadas proporcionales al tamaño de los conjuntos examinados; el costo real debe medirse con los datos concretos. El espacio auxiliar es (O(|U|+N)\) para la unión cubierta y los candidatos.

El exacto enumera \(\binom Nk\) subconjuntos. Una evaluación directa de la unión cuesta a lo sumo (O(I)\), por lo que una cota simple es (O(\binom Nk\,I)\), con memoria auxiliar proporcional a la unión y al candidato actual.

## 3. NP-dureza: reducción formal por umbral

### 3.1 Problemas de decisión

Usamos la versión de decisión de Maximum Coverage:

**MC-AT-MOST.** Entrada: universo finito (U\), conjuntos (S_1,\ldots,S_N\), entero (k\) y umbral entero (q\). Pregunta: ¿existe (A\subseteq\{1,\ldots,N\}\) tal que (|A|\leq k\) y (f(A)\geq q\)?

También se define:

**MC-EXACT.** Con la misma entrada, pregunta: ¿existe (A\) tal que (|A|=k\) y (f(A)\geq q\)?

El certificado es la lista de índices de (A\). Su tamaño es polinomial y el valor (f(A)\) se verifica recorriendo las incidencias de los conjuntos seleccionados; por tanto, ambas versiones pertenecen a NP. La versión de decisión de Maximum Coverage es NP-completa.

### 3.2 Transformación a selección de nodos

Dada una instancia de MC-AT-MOST, construimos una instancia de selección de nodos:

1. Creamos un nodo (v_i\) por cada conjunto (S_i\).
2. Asociamos al nodo (v_i\) exactamente el conjunto (S_i\).
3. Conservamos el límite (k\) y el umbral (q\).
4. Definimos la utilidad de una selección (A\) como (f(A)=|\bigcup_{v_i\in A}S_i|\).

No se agregan elementos ni incidencias y no se modifican los identificadores salvo por el cambio de nombre de conjunto a nodo.

### 3.3 Prueba de equivalencia de decisión

**Primera implicación.** Si la instancia original responde “sí”, existe (A\) con (|A|\leq k\) y (|\bigcup_{i\in A}S_i|\geq q\). Seleccionamos en la instancia transformada los nodos (v_i\) correspondientes a esos índices. La selección tiene a lo sumo (k\) nodos y, por la definición de la utilidad, conserva exactamente la unión; por tanto, su valor es al menos (q\). La instancia transformada también responde “sí”.

**Segunda implicación.** Si la instancia transformada responde “sí”, existe una selección de nodos (A'\) con (|A'|\leq k\) y utilidad al menos (q\). Asociando cada nodo (v_i\) con su conjunto (S_i\), obtenemos una colección de a lo sumo (k\) conjuntos cuya unión tiene exactamente el mismo tamaño que la utilidad de (A'\), y por tanto al menos (q\). La instancia original responde “sí”.

Así, la transformación conserva la respuesta para todo umbral (q\), no solo el valor de una solución particular.

Para MC-EXACT se aplica la misma transformación conservando la condición (|A|=k\). Si se desea pasar entre las versiones exactamente (k\) y a lo sumo (k\), la monotonicidad permite completar cualquier solución de tamaño menor con nodos no elegidos cuando (k\leq N\), sin reducir su cobertura. En consecuencia, ambas versiones tienen el mismo valor óptimo bajo esa condición, aunque sus restricciones de cardinalidad son distintas.

### 3.4 Tamaño y tiempo de la reducción

Sea (I=\sum_i|S_i|\) el número de incidencias de la entrada. Construir los (N\) nodos requiere (O(N)\); copiar o referenciar las listas de incidencias requiere (O(I)\); conservar (U\), (k\) y (q\) requiere tiempo lineal en su representación. El tamaño de salida es (O(N+|U|+I)\), y el tiempo de construcción es (O(N+|U|+I)\) si se copian las incidencias, o (O(N)\) adicional si se comparten referencias. Por tanto, la transformación es polinomial en el tamaño explícito de la entrada.

Como MC-AT-MOST es NP-completo y se reduce en tiempo polinomial a la decisión de selección de nodos, esta última es NP-difícil. Junto con la verificación polinomial de un certificado, su versión de decisión es NP-completa.

## 4. Variante con costos

Cada nodo tiene un costo (c_i>0\) y existe un presupuesto (C\). La restricción es:

\[
\sum_{i\in A}c_i\leq C.
\]

`greedy_budgeted_coverage` selecciona iterativamente un nodo factible maximizando ganancia marginal/costo y se detiene cuando no queda candidato factible o la ganancia marginal máxima es cero. Es una heurística implementada, no una demostración de una garantía de aproximación. Una garantía para Budgeted Maximum Coverage requiere especificar el algoritmo teórico, sus hipótesis y, según el resultado citado, el tratamiento del mejor singleton u otros pasos adicionales. No debe trasladarse la cota de cardinalidad (1-1/e\) sin esa justificación.

## 5. Simulación por rondas

La simulación ejecuta (T\) rondas. En cada ronda cada nodo falla independientemente con probabilidad (p\); los nodos fallidos se excluyen de la selección. Sobre los nodos activos se aplica Maximum Coverage voraz con límite (k\). Después se distribuye el presupuesto de la ronda entre los seleccionados.

La asignación de la ronda (t\) modifica las ganancias marginales base de los vecinos en la ronda (t+1\) mediante un factor (1+\alpha\sum_{j\in N(i)}x_j^{(t)}\). El factor se fija al inicio de la ronda siguiente, por lo que multiplica toda la fila marginal de un nodo por una constante no negativa y conserva su orden no creciente. Este modelo temporal no demuestra por sí solo submodularidad de una utilidad conjunta entre nodos; por ello, la garantía clásica de Maximum Coverage no se extiende automáticamente a la simulación acoplada.

## 6. Validación experimental

`experimentos/benchmark_complejidad.py` genera instancias sintéticas. Sus CSV y gráficas sirven para comparar tiempos en los tamaños y parámetros que declara el experimento. No son evidencia de ejecución sobre una entrada docente externa.

Para cada medición deben registrarse: archivo de entrada y huella (hash), parámetros, versión de Python, equipo, semilla cuando aplique, número de repeticiones, unidad de tiempo y salida/traza. No se deben combinar los resultados sintéticos con los de una instancia docente como si fueran una misma ejecución.

## 7. G2 variante 2: rondas con fallas

### 7.1 Modelo de entrada

Sea `T` el número de rondas, `N` la cantidad de nodos y `B` el presupuesto total compartido por toda la ejecución. Cada nodo `i` tiene una capacidad acumulada `c_i` y una tabla de utilidad `u_i(x)` definida para `0 <= x <= c_i`. La utilidad representa el valor total del nodo al recibir `x` unidades acumuladas.

En cada ronda `t`, `F_t` es el conjunto de nodos fallidos. Estos nodos no pueden recibir unidades en esa ronda. El presupuesto no utilizado permanece disponible para las rondas siguientes. Las restricciones de asignación son:

- Un nodo fallido recibe cero unidades en la ronda.
- Se seleccionan como máximo `k` participantes por ronda.
- La asignación acumulada de cada nodo no supera su capacidad.
- La suma de todas las asignaciones no supera `B`.

Las tablas de utilidad son no decrecientes y discretamente cóncavas: sus ganancias marginales son no negativas y no crecientes.

### 7.2 Programación dinámica exacta

`solve_g2_variant2` optimiza conjuntamente el calendario de asignaciones. Un estado contiene las unidades acumuladas por nodo que todavía puede afectar a rondas futuras y el presupuesto restante. Para cada ronda se enumeran los incrementos factibles sobre nodos activos, con a lo sumo `k` componentes positivas. La memoización conserva el mejor valor futuro de cada estado.

La programación dinámica es exacta para el objetivo de utilidad acumulada y las restricciones codificadas. El número de estados potenciales crece con el producto de las capacidades individuales; por eso existen límites configurables de estados y transiciones. Si se excede uno de ellos, el programa informa que no pudo completar la referencia exacta.

Esta referencia exacta optimiza la utilidad de asignación bajo las restricciones temporales. No utiliza `cubre` como función objetivo de selección.

### 7.3 Estrategia secuencial por cobertura y heap

`solve_g2_variant2_greedy` implementa una estrategia adicional inspirada en la organización del proyecto de referencia:

1. Excluye los nodos fallidos y aquellos que ya agotaron su capacidad.
2. Selecciona hasta `k` nodos con `greedy_max_coverage` sobre sus conjuntos `cubre`.
3. Calcula para cada seleccionado las ganancias marginales de las unidades que todavía puede recibir.
4. Distribuye el presupuesto global restante mediante `greedy_allocate`, que utiliza un max-heap.
5. Actualiza las capacidades acumuladas y conserva el saldo para la siguiente ronda.

La concavidad discreta es necesaria para que el reparto por heap sea óptimo entre los nodos seleccionados en esa ronda. Los incrementos marginales nulos no consumen presupuesto. Esta estrategia es voraz: la selección de cada ronda no optimiza conjuntamente las rondas futuras.

Ambos resultados son factibles bajo las restricciones verificadas. La utilidad de la estrategia secuencial se compara con la referencia exacta; la comparación es experimental para la política de selección por cobertura y no constituye por sí sola una garantía de aproximación.

### 7.4 Complejidad y validación

En una ronda, la selección voraz realiza como máximo `O(Nk)` evaluaciones marginales de cobertura. Si cada evaluación recorre hasta `d` elementos, el costo directo es `O(Nkd)`. El reparto por heap con `B_t` unidades en esa ronda cuesta `O(k + B_t log(k+1))`. Como el presupuesto es global, la suma de las unidades repartidas no supera `B`.

El verificador independiente recalcula fallas, cupos, asignaciones, capacidades acumuladas, presupuesto, cobertura seleccionada y utilidad final desde el JSON de entrada.

### 7.5 Supuestos de esta implementación

`presupuesto_total_nodo` se interpreta como capacidad acumulada durante todas las rondas; `presupuesto_ruido_B` es el presupuesto total compartido; y `utilidad[x]` es la utilidad final del nodo con `x` unidades acumuladas. Estas decisiones coinciden con el contrato de los casos JSON de esta entrega.

## Referencia clásica

Nemhauser, G. L., Wolsey, L. A., & Fisher, M. L. (1978). *An analysis of approximations for maximizing submodular set functions—I*. Mathematical Programming, 14, 265–294.


## 8. Cobertura presupuestada (G2-V1)

Sea V el conjunto de nodos, D_i el conjunto de elementos cubiertos por el nodo i, c_i > 0 su costo de participación y W el presupuesto. La función objetivo es:

    f(S) = | unión_{i en S} D_i |
    sujeto a: suma_{i en S} c_i <= W

La función es normalizada, monótona y submodular. El algoritmo base selecciona repetidamente el nodo factible con mayor razón de ganancia marginal/costo.

### 8.1 Algoritmo A

A compara el resultado del voraz por razón con el mejor singleton factible. Para maximización de una función monótona submodular bajo una única restricción de presupuesto, esta construcción alcanza la cota clásica (1 - 1/e)/2, bajo las hipótesis del resultado citado en la documentación de referencia.

Complejidad: el voraz realiza a lo sumo O(N^2) evaluaciones de ganancias marginales. Si una evaluación de cobertura recorre conjuntos de tamaño máximo d, el costo directo es O(N^2 d), además de la construcción de los conjuntos.

### 8.2 Algoritmo B

B enumera semillas factibles de tamaño uno, dos y tres. Para cada semilla triple ejecuta el voraz por razón sobre los nodos restantes y el presupuesto no consumido. La mejor solución entre todas las semillas es devuelta.

La enumeración de triples es O(N^3). Cada completado puede ejecutar hasta N iteraciones y revisar hasta N candidatos por iteración. Con costo O(d) por ganancia marginal, una cota conservadora es O(N^5 d). El límite configurable de semillas triples evita ejecuciones accidentales demasiado costosas.

En el caso de presupuesto único y función monótona submodular, el algoritmo B corresponde al esquema de enumeración parcial de tres elementos documentado en la referencia y alcanza la cota 1 - 1/e bajo sus hipótesis. Esta afirmación no debe trasladarse a variantes que agreguen restricciones adicionales sin una demostración específica.

### 8.3 Verificación independiente

La verificación se realiza en algoritmos/verificacion_independiente.py, separada del código que construye las soluciones. Para V1 recalcula costos y cobertura; para V2 comprueba rondas, fallas, cupos, capacidades y utilidad acumulada; para V3 reconstruye las funciones objetivo desde el grafo y las asignaciones. Una solución que no satisfaga las restricciones o cuyo valor reportado no coincida con el recálculo se rechaza.

### Referencias adicionales

- Khuller, S., Moss, A., & Naor, J. (1999). The budgeted maximum coverage problem. Information Processing Letters, 70(1), 39–45.
- Sviridenko, M. (2004). A note on maximizing a submodular set function subject to a knapsack constraint. Operations Research Letters, 32(1), 41–43.
- Krause, A., & Guestrin, C. (2005). A note on the budgeted maximization of submodular functions. Technical report.


## 9. Asignación con influencia entre vecinos (modelo de referencia)

El módulo algoritmos/asignacion_influencia_vecinal.py implementa una función objetivo acoplada:

    y_i = x_i + alpha * sum_{j en N(i)} w_ij * x_j
    U(x) = sum_i a_i * g(y_i)

La entrada incluye coeficientes positivos a_i, listas de adyacencia simétricas con pesos positivos w_ij, capacidades enteras r_i, presupuesto máximo B y alpha >= 0. Por defecto g(y)=log(1+y).

### 9.1 Ganancia marginal

Al incrementar en una unidad el nodo j, aumenta su propia entrada efectiva en una unidad y la de cada vecino i en alpha*w_ij. La ganancia marginal es:

    Delta_j(x) =
        a_j * [g(y_j + 1) - g(y_j)]
        + sum_{i vecino de j} a_i * [g(y_i + alpha*w_ij) - g(y_i)]

Si g es creciente y cóncava, las ganancias marginales no aumentan al incrementar cualquier componente de x. La función es monótona y DR-submodular sobre el retículo de asignaciones. Por ello, el voraz por unidad obtiene la garantía clásica 1 - 1/e respecto al óptimo bajo presupuesto cardinal de unidades y cotas superiores por nodo.

### 9.2 Voraz lazy greedy

greedy_neighbor_allocate mantiene un max-heap con cotas superiores de las ganancias marginales. Al extraer un candidato, recalcula su ganancia real; si ya no supera la siguiente cota, se reintroduce con la ganancia actualizada. Cuando sí es el máximo real, se asigna una unidad y se actualiza la entrada efectiva del nodo y sus vecinos.

Con N nodos, grado máximo d y B unidades asignadas, cada reevaluación cuesta O(1+d) y una operación de heap cuesta O(log N). Si R_t es el número de reevaluaciones en la iteración t, el costo es:

    O(N*d + sum_t R_t * (d + log N))
    <= O(N*d + B*N*(d + log N))

La cota depende de cuántas veces sea necesario reevaluar las prioridades. En el caso alpha=0 o sin aristas, cada unidad requiere una sola evaluación y se recupera el reparto separable por heap.

### 9.3 Referencia exacta

exact_neighbor_allocate enumera asignaciones enteras factibles y evalúa la función objetivo desde cero. Es exponencial en las capacidades y está limitada por max_allocations; se utiliza para contrastar instancias pequeñas, no para producción.

Este módulo implementa el modelo de vecinos de la referencia sin sustituir los escenarios aditivo y de competencia que ya utiliza optimizacion_interacciones_grafo.py. Son funciones objetivo diferentes y deben compararse únicamente cuando el modelo y los datos de entrada correspondan.
