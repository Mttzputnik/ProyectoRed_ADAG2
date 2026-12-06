# G2 variante 3 — modelo matemático y supuestos del equipo

## 1. Estado de la especificación

El enunciado indica que asignar presupuesto a un nodo afecta las funciones de utilidad de sus vecinos, pero no proporciona una ecuación para cuantificar ese efecto. El archivo \`datos/administrados/README.md\` identifica dos escenarios (aditivo y competencia), un grafo no dirigido, el vector \`h\` del caso aditivo y la condición de que el voraz por ganancia total no alcanza el óptimo en competencia.

Por tanto, las ecuaciones de este documento son **supuestos de modelado propuestos por el equipo**. No se presentan como fórmulas oficiales del docente.

## 2. Notación y restricciones comunes

- \(V=\{1,\ldots,N\}\): conjunto de nodos.
- \(E\): aristas no dirigidas, sin lazos ni duplicados.
- \(N(i)\): vecinos del nodo \(i\).
- \(d_i=|N(i)|\): grado del nodo \(i\).
- \(x_i\in\mathbb{Z}_{\geq0}\): unidades asignadas al nodo \(i\).
- \(c_i\): capacidad máxima del nodo \(i\).
- \(u_i(x_i)\): utilidad individual de la tabla \`utilidad\`.
- \(B\): presupuesto global máximo.
- \(\gamma\geq0\): intensidad de interacción.

Las restricciones son:

\[
0\leq x_i\leq c_i,\qquad
\sum_{i\in V}x_i\leq B.
\]

**Supuesto adicional:** interpretamos \(B\) como presupuesto máximo, no como obligación de gastarlo completamente. Esto permite que una penalización de competencia haga inconveniente consumir una unidad adicional. El exacto y el voraz pueden dejar presupuesto sin usar.

Las tablas \(u_i\) deben ser no decrecientes y discretamente cóncavas. La concavidad discreta se valida comprobando que las ganancias marginales \(u_i(x+1)-u_i(x)\) no aumenten con \(x\).

## 3. Escenario aditivo: influencia positiva por arista

### 3.1 Supuesto del equipo

Interpretamos \(h(x_j)\) como la influencia positiva que el nodo \(j\) transmite a cada vecino cuando recibe \(x_j\) unidades. La utilidad local percibida por \(i\) se modela como:

\[
U_i(\mathbf{x})=
u_i(x_i)+\gamma\sum_{j\in N(i)}h(x_j).
\]

La utilidad conjunta suma las utilidades locales:

\[
\begin{aligned}
F_A(\mathbf{x})
&=\sum_{i\in V}U_i(\mathbf{x})\\
&=\sum_{i\in V}u_i(x_i)
+\gamma\sum_{i\in V}d_i h(x_i).
\end{aligned}
\]

La segunda igualdad cuenta cada contribución \(h(x_i)\) una vez por cada vecino que recibe su influencia.

### 3.2 Consecuencia algorítmica

La función se separa por nodos. La ganancia marginal de asignar una unidad adicional al nodo \(i\) es:

\[
\Delta_i(x_i)=
[u_i(x_i+1)-u_i(x_i)]
+\gamma d_i[h(x_i+1)-h(x_i)].
\]

Si \(u_i\) y \(h\) son discretamente cóncavas y \(\gamma,d_i\geq0\), las marginales \(\Delta_i\) son no crecientes. Por tanto, el voraz que asigna cada unidad a la mayor marginal disponible es óptimo para este modelo separable, mediante el argumento de intercambio del reparto cóncavo.

En la instancia JSON, \(h=[0,3,5,6]\), \(B=8\), \(\gamma=1\). La asignación obtenida por voraz y exacto es:

| Nodo | Unidades |
|---|---:|
| N01 | 0 |
| N02 | 1 |
| N03 | 1 |
| N04 | 1 |
| N05 | 2 |
| N06 | 0 |
| N07 | 1 |
| N08 | 1 |
| N09 | 1 |
| N10 | 0 |

La utilidad conjunta bajo esta definición es 118. Es un resultado del supuesto del equipo, no un resultado oficial entregado por el enunciado.

## 4. Escenario de competencia: penalización por solapamiento

### 4.1 Supuesto del equipo

Interpretamos que dos nodos adyacentes compiten cuando ambos reciben presupuesto y generan utilidad. Para cada arista, descontamos una vez la menor de las dos utilidades individuales:

\[
F_C(\mathbf{x})=
\sum_{i\in V}u_i(x_i)
-\gamma\sum_{(i,j)\in E}
\min(u_i(x_i),u_j(x_j)).
\]

La penalización representa una contribución solapada entre vecinos. No se añaden pesos por arista porque el JSON no los proporciona; todas las aristas tienen el mismo peso implícito, igual a uno.

Esta es una elección de modelado del equipo. Otras funciones de competencia podrían ser razonables, pero no están especificadas por los archivos de entrada.

### 4.2 Por qué el voraz puede fallar

El voraz evalúa el cambio de la **función conjunta completa** al probar cada unidad adicional. No ordena simplemente las utilidades individuales.

En el JSON de competencia, con \(B=2\) y \(\gamma=1\):

- El voraz asigna una unidad a N10 y otra a N10; obtiene 16.
- El exacto asigna dos unidades a N09; obtiene 18.

Así, el voraz no alcanza el óptimo, como indica la pista de \`README.md\`. Esta coincidencia es una comprobación de consistencia de la propuesta, no una prueba de que la fórmula sea la que el docente tenía en mente.

## 5. Algoritmos implementados

### Voraz

1. Iniciar con \(x_i=0\) para todos los nodos.
2. Para cada unidad disponible, probar incrementar en uno cada nodo que no haya alcanzado su capacidad.
3. Calcular la diferencia entre la utilidad conjunta candidata y la actual.
4. Elegir el nodo con mayor diferencia estrictamente positiva.
5. Detenerse si no hay incremento positivo o se agota \(B\).

En ambos escenarios se recalcula la función conjunta completa. En competencia, el incremento de un nodo puede cambiar las penalizaciones de varias aristas.

### Exacto

Enumera todos los vectores enteros factibles \(\mathbf{x}\) que satisfacen las capacidades y el presupuesto máximo, y conserva el de mayor utilidad conjunta. Se usa como referencia para instancias pequeñas, no como algoritmo escalable.

## 6. Complejidad de la implementación

Sea:

\[
C=\prod_{i=1}^{N}(\min(c_i,B)+1),
\]

una cota superior simple para el número de vectores que examina la enumeración; la restricción presupuestaria reduce el número real.

- Evaluar una asignación cuesta \(O(N+|E|)\).
- Exacto: \(O(C(N+|E|))\) tiempo y \(O(N)\) espacio auxiliar para el vector y la recursión, sin contar la entrada.
- Voraz: como máximo \(B\) iteraciones; en cada iteración prueba hasta \(N\) nodos y evalúa la función completa. Cota: \(O(BN(N+|E|))\) tiempo y \(O(N+|E|)\) espacio incluyendo la representación del grafo.

La cota del exacto es exponencial en el número de nodos en el peor caso. La cota del voraz corresponde a esta implementación directa, que prioriza claridad y reevaluación correcta de la función conjunta.

## 7. Garantías y límites

- Para el modelo aditivo propuesto, la separabilidad y concavidad discreta permiten demostrar optimalidad del voraz de asignación.
- Para el modelo de competencia propuesto, no se afirma optimalidad del voraz ni una razón de aproximación. El exacto permite medir su desviación en instancias pequeñas.
- La garantía \(1-1/e\) de Maximum Coverage del enunciado no se transfiere automáticamente a estas funciones de asignación con interacciones en aristas.
- La validación comprueba estructura, identificadores, aristas, capacidades, presupuesto, monotonía y concavidad de las tablas.
- El resultado experimental del archivo de diez nodos no sustituye el benchmark con al menos cinco tamaños crecientes que exige el proyecto.

## 8. Archivos y ejecución

- Implementación: \`algoritmos/optimizacion_interacciones_grafo.py\`.
- Pruebas: \`pruebas/test_interacciones_grafo.py\`.
- Datos: \`datos/administrados/interacciones_grafo.json\`.
- Ejecución: \`python -m algoritmos.optimizacion_interacciones_grafo\`.
- Pruebas: \`python -m unittest discover -s pruebas -p "test_interacciones_grafo.py" -v\` o la suite completa.
