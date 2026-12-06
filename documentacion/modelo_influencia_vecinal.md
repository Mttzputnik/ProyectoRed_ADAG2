# G2-V3 adicional: influencia vecinal ponderada

## Alcance

Se integra como contrato independiente `variante_3_vecinal`. No sustituye los escenarios aditivo y competencia de G2-V3: son formulaciones diferentes. Este modelo adicional es una hipótesis explícita del equipo y no una fórmula oficial atribuida al enunciado.

Cada nodo tiene coeficiente (a_i>0), capacidad entera (c_i), y cada arista no dirigida ((i,j)) tiene peso (w_{ij}>0). La asignación (x_i) es entera y no negativa:
[
0\le x_i\le c_i,\quad \sum_i x_i\le B.
]

## Objetivo

La entrada efectiva incorpora la asignación del nodo y la influencia de sus vecinos:
[
y_i=x_i+\alpha\sum_{j\in N(i)}w_{ij}x_j.
]
Con (g(y)=\log(1+y)):
[
F(\mathbf{x})=\sum_i a_i\log\left(1+x_i+\alpha\sum_{j\in N(i)}w_{ij}x_j\right).
]
Se requiere (\alpha\ge0), coeficientes positivos y pesos no negativos (el formato de aristas exige pesos estrictamente positivos; no incluir arista equivale a peso cero).

## Propiedades y garantías

Sea (A_{ij}\ge0) la matriz que transforma asignaciones en entradas efectivas. Cada término (a_i\log(1+(A x)_i)) es creciente y cóncavo, por ser composición de log creciente-cóncava con una función afín no negativa. La suma conserva ambas propiedades.

La marginal de incrementar (x_j) es una suma de diferencias logarítmicas de nodos afectados por (j). Como log es cóncava, esa marginal no aumenta cuando crecen las coordenadas de la asignación: se cumple diminishing returns (DR) en la retícula entera. Por tanto, bajo presupuesto uniforme de unidades y cotas individuales, el greedy que selecciona la mayor marginal disponible tiene garantía (1-1/e) para maximización monótona DR-submodular sobre retícula. Esta garantía es específica de esta función y estas restricciones; no se transfiere al modelo de competencia ni a cualquier formulación con costos.

El lazy greedy mantiene marginales anteriores como cotas superiores: por DR, tras otras asignaciones una marginal solo puede disminuir. Reevalúa el candidato extraído y lo acepta cuando su marginal actual no es menor que la siguiente cota. El exacto enumera todos los vectores factibles y es óptimo global solo si termina antes del límite. Una búsqueda local adicional parte del greedy y prueba transferencias de una unidad entre nodos; cada movimiento se acepta solo si mejora estrictamente la utilidad. Es un refinamiento empírico, no una garantía de óptimo global.

## Complejidad

Sea (n=|V|), (m=|E|), (B'=\min(B,\sum_i c_i)), y (d_j) el grado del nodo candidato (j). Una evaluación marginal cuesta (O(d_j+1)). Una cota conservadora para el greedy es (O(B'n(n+m))) en el peor caso de reevaluar hasta (n) candidatos por unidad; el costo real aprovecha grados dispersos. El espacio de grafo, heap, entradas efectivas y traza es (O(n+m+B')).

El exacto explora (S=|\{x\in\mathbb Z^n:0\le x_i\le c_i,\sum_i x_i\le B\}|) vectores, con tiempo (O(S(n+m))) y espacio auxiliar (O(n)), aparte de la entrada.

## Reproducibilidad

```bash
python -m algoritmos.ejecutor_casos datos/administrados/influencia_vecinal.json
python -m experimentos.benchmark_influencia_vecinal --repetitions 5 --seed 2026
```

El benchmark compara lazy greedy, búsqueda local y exacto cuando cabe; mide tiempo mediano, memoria pico Python, densidad, alpha, calidad contra exacto, cota tangente y proxy del espacio de búsqueda. No se presentan mediciones sintéticas como resultados de una red real.
