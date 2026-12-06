# G2-V3 adicional: influencia vecinal ponderada

## Alcance y contrato

Se integra como contrato independiente \`variante_3_vecinal\`. No sustituye los escenarios aditivo y competencia de G2-V3: son formulaciones diferentes. Este modelo adicional es una hipótesis explícita del equipo y no una fórmula oficial atribuida al enunciado.

Cada nodo \(i\) tiene coeficiente \(a_i>0\) y capacidad entera \(c_i\). Cada arista no dirigida \((i,j)\) tiene peso \(w_{ij}>0\). La asignación \(x_i\) es entera y no negativa:

\[
0\le x_i\le c_i,\qquad \sum_i x_i\le B.
\]

## Función objetivo

La entrada efectiva incorpora la asignación del nodo y la influencia transmitida por sus vecinos:

\[
y_i=x_i+\alpha\sum_{j\in N(i)}w_{ij}x_j.
\]

Con \(g(y)=\log(1+y)\), la utilidad es:

\[
F(\mathbf{x})=\sum_i a_i\log\left(1+x_i+
\alpha\sum_{j\in N(i)}w_{ij}x_j\right).
\]

Se requiere \(\alpha\ge0\), coeficientes positivos y pesos no negativos. El formato de aristas exige pesos estrictamente positivos; no incluir una arista equivale a peso cero.

## Propiedades y garantías

Sea \(A_{ij}\ge0\) la matriz que transforma asignaciones en entradas efectivas. Cada término \(a_i\log(1+(A\mathbf{x})_i)\) es creciente y cóncavo, por ser composición de log creciente-cóncava con una función afín no negativa. La suma conserva ambas propiedades.

La marginal de incrementar \(x_j\) es una suma de diferencias logarítmicas de los nodos afectados por \(j\). Como log es cóncava, esa marginal no aumenta cuando crecen las coordenadas de la asignación: se cumple *diminishing returns* (DR) en la retícula entera. Bajo presupuesto uniforme de unidades y cotas individuales, el greedy que selecciona la mayor marginal disponible tiene garantía \(1-1/e\) para maximización monótona DR-submodular sobre retícula. Esta garantía es específica de esta función y estas restricciones; no se transfiere al modelo de competencia ni a formulaciones con costos arbitrarios.

El lazy greedy mantiene marginales anteriores como cotas superiores: por DR, tras otras asignaciones una marginal solo puede disminuir. Reevalúa el candidato extraído y lo acepta cuando su marginal actual no es menor que la siguiente cota.

La búsqueda local parte de la asignación greedy y prueba transferencias de una unidad entre nodos. Solo acepta movimientos que mejoran estrictamente la utilidad. Es un refinamiento empírico; no tiene garantía de óptimo global.

El exacto enumera todos los vectores factibles y devuelve el óptimo global solo si termina antes del límite de enumeración.

## Cota superior continua por tangente

La relajación continua permite \(z_i\in[0,c_i]\) y \(\sum_i z_i\le B\). Para cualquier punto factible \(\mathbf{x}^0\), por concavidad:

\[
F(\mathbf{z})\le F(\mathbf{x}^0)+
\nabla F(\mathbf{x}^0)^T(\mathbf{z}-\mathbf{x}^0).
\]

Se maximiza el lado derecho sobre la caja y el presupuesto. Es un problema lineal: se asigna capacidad continua primero a las coordenadas con mayor derivada. El valor obtenido es una cota superior válida del óptimo de la relajación y, por tanto, del óptimo entero. La implementación calcula la tangente en la solución greedy. La cota puede ser holgada y no debe confundirse con una solución continua óptima.

## Complejidad

Sea \(n=|V|\), \(m=|E|\), \(B'=\min(B,\sum_i c_i)\), y \(d_j\) el grado del nodo candidato \(j\).

- Una evaluación marginal cuesta \(O(d_j+1)\).
- Una cota conservadora para lazy greedy es \(O(B'n(n+m))\) en el peor caso de reevaluar hasta \(n\) candidatos por unidad. En grafos dispersos, las evaluaciones individuales aprovechan los grados bajos.
- El espacio de adyacencias, heap, entradas efectivas y traza es \(O(n+m+B')\).
- La búsqueda local evalúa hasta \(O(n^2)\) transferencias por iteración. Con \(I\) movimientos aceptados y evaluación directa de la función objetivo, la cota conservadora es \(O(In^2(n+m))\).
- La cota tangente calcula el gradiente y ordena las derivadas: \(O(m+n\log n)\).
- El exacto explora \(S=|\{\mathbf{x}\in\mathbb{Z}^n:0\le x_i\le c_i,\sum_i x_i\le B\}|\) vectores, con tiempo \(O(S(n+m))\) y espacio auxiliar \(O(n)\), aparte de la entrada.

## Reproducibilidad

\`\`\`bash
python -m algoritmos.ejecutor_casos datos/administrados/influencia_vecinal.json
python -m experimentos.benchmark_influencia_vecinal --repetitions 5 --seed 2026
\`\`\`

El benchmark compara lazy greedy, búsqueda local y exacto cuando cabe. Registra tiempo mediano, memoria pico de Python, densidad, alpha, calidad respecto al exacto, cota tangente y proxy del espacio de búsqueda. La memoria de \`tracemalloc\` no equivale a la memoria residente total del proceso. No se presentan mediciones sintéticas como resultados de una red real.


## Relajación Frank-Wolfe

El módulo `cotas_continuas_vecinales.py` trabaja con la misma función logarítmica y relaja las variables enteras a variables reales dentro de la caja de capacidades y la restricción de presupuesto. Frank-Wolfe usa como oráculo lineal la ordenación de las derivadas: asigna capacidad continua a las coordenadas con mayor derivada positiva.

La búsqueda de paso maximiza la función cóncava sobre el segmento entre el punto actual y la solución del oráculo. En cada iteración se calcula un plano tangente. Como el objetivo es cóncavo, el máximo del plano tangente sobre la región factible es una cota superior válida; el algoritmo conserva la menor cota calculada. El gap dual corresponde a la diferencia entre el producto del gradiente con el punto del oráculo y con el punto actual.

El criterio de tolerancia es numérico. Si se alcanza el máximo de iteraciones, se devuelve el mejor punto y la cota encontrada, sin afirmar convergencia completa. La relajación es específica de (g(y)=\log(1+y)), cuya derivada está implementada de forma explícita.

Ejecución del benchmark ampliado:

```bash
python -m experimentos.benchmark_vecinal_ampliado --repetitions 3 --seed 2026
```

El CSV contiene tiempos medianos, reevaluaciones del lazy greedy, gap dual, iteraciones, cotas y comparación exacta cuando la instancia es pequeña. El archivo JSON de regresión informa (R^2) descriptivo; no demuestra la complejidad asintótica.
