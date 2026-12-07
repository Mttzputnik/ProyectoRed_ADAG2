# Informe de segunda entrega — G2 · ADAG 2026-B

## Equipo

| Integrante | Código |
|---|---:|
| Mateo Andrés Fracica Calderón | 11419 |
| Andrés Felipe Ríos Castaño | 31381 |

## Alcance

Este informe reúne implementación, análisis teórico, garantías o contraejemplos y mediciones de G2-V1, G2-V2 y G2-V3. Las entradas y evidencias reproducibles se mantienen en el repositorio. La formalización y reducción de NP-dureza de la primera entrega no se modifican.

## Matriz de cumplimiento G2

| Requisito | Implementación y evidencia |
|---|---|
| V1: costos distintos y comparación entre greedy por utilidad/costo y mejor singleton | `budgeted_coverage_algorithm_a` en `algoritmos/variantes_cobertura_costos.py`; se informa cobertura, costo y traza. |
| V1: garantía de (\frac12(1-1/e)) | Khuller, Moss y Naor (1999), bajo las hipótesis de Budgeted Maximum Coverage; no se extiende al greedy por razón aislado ni al algoritmo B. |
| V2: rondas con fallas de probabilidad (q) | `algoritmos/politicas_gasto_rondas.py`, fallas Bernoulli independientes por nodo y ronda, con semilla reproducible. |
| V2: políticas uniforme y concentrada | `budget_schedule`: cuota uniforme (\lfloor B/T\rfloor) y concentrada proporcional a (T-t+1). |
| V2: traslado de remanentes | `remanente_trasladado` en cada traza; se acumula a la cuota siguiente. El residuo uniforme no programado se reporta por separado. |
| V2: complejidad y medición | Análisis en este informe y `documentacion/analisis_teorico.md`; benchmarks en cinco tamaños. |
| V3 aditivo: optimalidad del greedy | Objetivo separable y marginales discretas no crecientes; demostración por intercambio en el análisis teórico. |
| V3 competencia: contraejemplo de dos nodos | `datos/suministrados/control_competencia_dos_nodos.json`; greedy con utilidad 7 y óptimo con utilidad 9. |
| V3 competencia: mejora por transferencia de bloques | `algoritmos/heuristica_competencia.py` y prueba de aceptación; el control alcanza utilidad 9. |
| Pruebas de regresión | `pruebas/test_variantes_cobertura_costos.py`, `pruebas/test_optimizacion_rondas_fallas.py` y `pruebas/test_interacciones_grafo.py`. |
| Benchmarks en cinco tamaños | `experimentos/benchmark_cobertura_costos.py` y `experimentos/benchmark_segunda_entrega.py`. |
| README, manual e interfaz | Comandos documentados; los casos G2 se ejecutan desde CLI y desde «Ejecutar caso» en Streamlit. |


## Protocolo experimental

- Versión de Python registrada: 3.12.16.
- Plataforma registrada: Linux-7.0.0-1020-azure-x86_64-with-glibc2.43.
- Repeticiones por punto: 5.
- Semillas registradas: 2034, 2036, 2038, 2040, 2042, 2046, 2066, 2106, 2186, 3030, 3032, 3034, 3036, 3038.
- Las tablas muestran medianas en milisegundos. «Escala T(N)» es un proxy del término de mayor orden evaluado con los parámetros de cada instancia; en V1 y V2 se fija τ=1. «ms/T-proxy» divide el tiempo observado por esa escala para facilitar la comparación entre tamaños dentro del mismo algoritmo. Ninguna columna predice segundos ni demuestra una cota asintótica.
- Las cifras son específicas de esta ejecución y del equipo indicado; se regeneran con los comandos al final.

## G2-V1 — Cobertura con costos de participación

### Formulación, algoritmo y garantía

Con N candidatos, universo U, conjuntos Sᵢ y costos positivos cᵢ, se maximiza f(A)=|⋃ᵢ∈A Sᵢ| sujeto a Σᵢ∈A cᵢ≤C. La función es monótona y submodular. El algoritmo A devuelve lo mejor entre greedy por ganancia marginal/costo y el mejor nodo individual factible. Bajo las hipótesis de Budgeted Maximum Coverage, la garantía es ½(1−1/e), según Khuller, Moss y Naor (1999). No se atribuye esa garantía al greedy por razón aislado ni al algoritmo B.

El algoritmo A cuesta O(N²τ). El algoritmo B enumera hasta O(N³) semillas y completa cada una con greedy, con cota conservadora O(N⁵τ), limitada por `max_seed_combinations`. La referencia exacta enumera subconjuntos, O(2ᴺNτ). Aquí τ representa el costo de evaluar una ganancia marginal de cobertura.

### Tamaño de entrada y medición

Se midieron N=8, 10, 12, 14, 16 candidatos, |U|=6N, densidad 0.16, presupuesto igual al 45 % del costo agregado y cinco repeticiones por algoritmo. La escala T(N) tabulada corresponde al término principal de cada cota.

| N | \|U\| | Algoritmo | Mediana (ms) | Escala T(N), τ=1 | ms/T-proxy | Cota | Cobertura | Cobertura/exacto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8 | 48 | Algoritmo A | 0.034 | 64 | 0.000525 | O(N^2*tau) | 34 | 1 |
| 8 | 48 | Algoritmo B | 0.841 | 32,768 | 2.57e-05 | O(N^5*tau) | 34 | 1 |
| 8 | 48 | Referencia exacta | 0.210 | 2,048 | 0.000103 | O(2^N*N*tau) | 34 | 1 |
| 8 | 48 | Voraz por razón | 0.035 | 64 | 0.000545 | O(N^2*tau) | 34 | 1 |
| 10 | 60 | Algoritmo A | 0.049 | 100 | 0.000494 | O(N^2*tau) | 41 | 1 |
| 10 | 60 | Algoritmo B | 2.927 | 100,000 | 2.93e-05 | O(N^5*tau) | 41 | 1 |
| 10 | 60 | Referencia exacta | 0.949 | 10,240 | 9.27e-05 | O(2^N*N*tau) | 41 | 1 |
| 10 | 60 | Voraz por razón | 0.043 | 100 | 0.000433 | O(N^2*tau) | 41 | 1 |
| 12 | 72 | Algoritmo A | 0.058 | 144 | 0.000404 | O(N^2*tau) | 61 | 0.9839 |
| 12 | 72 | Algoritmo B | 8.039 | 248,832 | 3.23e-05 | O(N^5*tau) | 62 | 1 |
| 12 | 72 | Referencia exacta | 4.464 | 49,152 | 9.08e-05 | O(2^N*N*tau) | 62 | 1 |
| 12 | 72 | Voraz por razón | 0.048 | 144 | 0.000333 | O(N^2*tau) | 61 | 0.9839 |
| 14 | 84 | Algoritmo A | 0.071 | 196 | 0.000364 | O(N^2*tau) | 68 | 1 |
| 14 | 84 | Algoritmo B | 17.673 | 537,824 | 3.29e-05 | O(N^5*tau) | 68 | 1 |
| 14 | 84 | Referencia exacta | 19.429 | 229,376 | 8.47e-05 | O(2^N*N*tau) | 68 | 1 |
| 14 | 84 | Voraz por razón | 0.059 | 196 | 0.0003 | O(N^2*tau) | 68 | 1 |
| 16 | 96 | Algoritmo A | 0.096 | 256 | 0.000373 | O(N^2*tau) | 83 | 1 |
| 16 | 96 | Algoritmo B | 39.677 | 1,048,576 | 3.78e-05 | O(N^5*tau) | 83 | 1 |
| 16 | 96 | Referencia exacta | 91.869 | 1,048,576 | 8.76e-05 | O(2^N*N*tau) | 83 | 1 |
| 16 | 96 | Voraz por razón | 0.083 | 256 | 0.000323 | O(N^2*tau) | 83 | 1 |

### Interpretación

La columna cobertura/exacto compara cada salida con la referencia exacta de la misma instancia; no reemplaza la garantía teórica. La referencia exacta también se midió en cada tamaño.

## G2-V2 — Rondas con fallas

### Formulación y complejidad

Se realizan T rondas; en cada ronda los nodos fallan independientemente con probabilidad q. Se eligen como máximo k nodos activos y se asigna el presupuesto usando marginales cóncavas. Se comparan cuotas uniformes ⌊B/T⌋ con cuotas concentradas proporcionalmente a T−t+1. El presupuesto programado no consumido pasa a la siguiente ronda.

Sea τ el costo de evaluar una ganancia marginal. La selección voraz por ronda cuesta O(Nkτ), el filtrado/preparación O(N) y el heap de asignación O(b′ₜ log(N+1)). Sumando rondas se obtiene O(T(Nkτ+N)+B log(N+1)), que satisface la cota solicitada O(T(Nkτ+N+B log N)).

### Tamaño de entrada y medición

Se midieron N=10, 20, 40, 80, 160, T=4, q=0.2, k=max(1,⌊N/2⌋), B=2N y ambas políticas, con cinco repeticiones por punto. La escala numérica usa τ=1 y log₂(N+1).

| N | T | k | B | Política | Mediana (ms) | Escala T(N), τ=1 | ms/T-proxy | Utilidad |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 4 | 5 | 20 | Concentrado al inicio | 0.310 | 309.189 | 0.001 | 187 |
| 10 | 4 | 5 | 20 | Uniforme | 0.287 | 309.189 | 0.000928 | 181 |
| 20 | 4 | 10 | 40 | Concentrado al inicio | 0.437 | 1,055.693 | 0.000414 | 369 |
| 20 | 4 | 10 | 40 | Uniforme | 0.513 | 1,055.693 | 0.000486 | 375 |
| 40 | 4 | 20 | 80 | Concentrado al inicio | 0.934 | 3,788.604 | 0.000247 | 755 |
| 40 | 4 | 20 | 80 | Uniforme | 0.983 | 3,788.604 | 0.000259 | 758 |
| 80 | 4 | 40 | 160 | Concentrado al inicio | 2.270 | 14,134.376 | 0.000161 | 1,546 |
| 80 | 4 | 40 | 160 | Uniforme | 2.374 | 14,134.376 | 0.000168 | 1,483 |
| 160 | 4 | 80 | 320 | Concentrado al inicio | 6.488 | 54,185.893 | 0.00012 | 2,953 |
| 160 | 4 | 80 | 320 | Uniforme | 7.028 | 54,185.893 | 0.00013 | 2,828 |

### Residuo uniforme

Para gasto uniforme, R=B−T⌊B/T⌋ queda inicialmente sin programar. Se distingue del remanente de las cuotas que sí se traslada. Para B=16 y T=3 se programan (5,5,5) y R=1; el residuo no programado no se incorpora al presupuesto de otra ronda. Esta es la interpretación explícita del código y debe confirmarse con el docente porque la frase «lo no gastado pasa a la ronda siguiente» también podría interpretarse como traslado de todo saldo. La evidencia del caso está en `resultados/controles_g2/`.

## G2-V3 — Interacciones en grafos

### Modelo aditivo: optimalidad

El objetivo implementado es F(x)=Σᵢuᵢ(xᵢ)+γΣ_(i,j)∈E(h(xᵢ)+h(xⱼ)). Reordenando la suma de aristas, F(x)=Σᵢ[uᵢ(xᵢ)+γ·grado(i)·h(xᵢ)], que es separable. Si las utilidades y h son discretamente cóncavas y no decrecientes, las marginales combinadas no crecen; por intercambio, el greedy de mayor marginal es óptimo.

### Modelo de competencia: control y complejidad

En el control oficial, A y B están unidos, γ=1, presupuesto 2, uA=(0,6,7) y uB=(0,5,9). El greedy produce (2,0), utilidad 7; el óptimo es (0,2), utilidad 9. La búsqueda local por transferencias debe llegar a 9; no se afirma garantía universal para competencia.

Para N nodos, M aristas y presupuesto B, el greedy medido usa O(BN(N+M)); la búsqueda local se acota conservadoramente por O(B²N⁴(N+M)). La referencia exacta se acota por O(S(N+M)), donde S=∏ᵢ(capacidadᵢ+1), antes de considerar podas.

### Tamaño de entrada y medición

Se midieron ambos modelos en N=4, 6, 8, 10, 12, capacidad 2 por nodo, B=N, γ=0.5 y densidad aproximada 0.35. Las instancias se generan con semillas registradas. El exacto se omite si S supera 500 000 estados; en esos casos no se informa razón respecto al óptimo.

| Modelo | N | M | Método | Mediana (ms) | Escala T(N) | ms/T-proxy | Cota | Utilidad | Razón/exacto | Exacto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aditivo | 4 | 2 | Referencia exacta | 0.145 | 486 | 0.000298 | O(S*(N+M)) | 44 | 1 | sí |
| aditivo | 4 | 2 | Voraz | 0.050 | 96 | 0.000519 | O(B*N*(N+M)) | 44 | 1 | sí |
| competencia | 4 | 2 | Referencia exacta | 0.129 | 486 | 0.000266 | O(S*(N+M)) | 38 | 1 | sí |
| competencia | 4 | 2 | Voraz | 0.044 | 96 | 0.000463 | O(B*N*(N+M)) | 38 | 1 | sí |
| competencia | 4 | 2 | Búsqueda local | 0.077 | 24,576 | 3.15e-06 | O(B^2*N^4*(N+M)) | 38 | 1 | sí |
| aditivo | 6 | 5 | Referencia exacta | 1.337 | 8,019 | 0.000167 | O(S*(N+M)) | 73.500 | 1 | sí |
| aditivo | 6 | 5 | Voraz | 0.115 | 396 | 0.00029 | O(B*N*(N+M)) | 73.500 | 1 | sí |
| competencia | 6 | 5 | Referencia exacta | 1.360 | 8,019 | 0.00017 | O(S*(N+M)) | 57 | 1 | sí |
| competencia | 6 | 5 | Voraz | 0.098 | 396 | 0.000248 | O(B*N*(N+M)) | 57 | 1 | sí |
| competencia | 6 | 5 | Búsqueda local | 0.165 | 513,216 | 3.21e-07 | O(B^2*N^4*(N+M)) | 57 | 1 | sí |
| aditivo | 8 | 10 | Referencia exacta | 13.365 | 118,098 | 0.000113 | O(S*(N+M)) | 97 | 1 | sí |
| aditivo | 8 | 10 | Voraz | 0.204 | 1,152 | 0.000177 | O(B*N*(N+M)) | 97 | 1 | sí |
| competencia | 8 | 10 | Referencia exacta | 15.971 | 118,098 | 0.000135 | O(S*(N+M)) | 62.500 | 1 | sí |
| competencia | 8 | 10 | Voraz | 0.231 | 1,152 | 0.0002 | O(B*N*(N+M)) | 62.500 | 1 | sí |
| competencia | 8 | 10 | Búsqueda local | 0.376 | 4,718,592 | 7.96e-08 | O(B^2*N^4*(N+M)) | 62.500 | 1 | sí |
| aditivo | 10 | 16 | Referencia exacta | 137.109 | 1,535,274 | 8.93e-05 | O(S*(N+M)) | 154 | 1 | sí |
| aditivo | 10 | 16 | Voraz | 0.357 | 2,600 | 0.000137 | O(B*N*(N+M)) | 154 | 1 | sí |
| competencia | 10 | 16 | Referencia exacta | 186.167 | 1,535,274 | 0.000121 | O(S*(N+M)) | 95 | 1 | sí |
| competencia | 10 | 16 | Voraz | 0.471 | 2,600 | 0.000181 | O(B*N*(N+M)) | 95 | 1 | sí |
| competencia | 10 | 16 | Búsqueda local | 0.742 | 26,000,000 | 2.85e-08 | O(B^2*N^4*(N+M)) | 95 | 1 | sí |
| aditivo | 12 | 23 | Voraz | 0.612 | 5,040 | 0.000122 | O(B*N*(N+M)) | 212 | — | no |
| competencia | 12 | 23 | Voraz | 0.805 | 5,040 | 0.00016 | O(B*N*(N+M)) | 98.500 | — | no |
| competencia | 12 | 23 | Búsqueda local | 1.818 | 104,509,440 | 1.74e-08 | O(B^2*N^4*(N+M)) | 106.500 | — | no |

### Interpretación

En el aditivo, la igualdad greedy/exacto en los tamaños medidos es consistente con la demostración, pero no la sustituye. En competencia, la razón greedy/exacto es evidencia empírica solo para las instancias donde el exacto terminó.

## Casos de control, pruebas y reproducibilidad

Los cinco expedientes incluyen entrada, informe, resultado, trazas, verificación independiente y metadatos:

- V1: `resultados/controles_g2/` — control de costos.
- V2: misma ruta — políticas uniforme y concentrada, semilla 2026, y el caso adicional B=16, T=3.
- V3: misma ruta — JSON oficial de competencia, voraz, óptimo y transferencias.

Las pruebas se ejecutan con:

```bash
python -m compileall -q algoritmos pruebas interfaz experimentos
python -m unittest discover -s pruebas -v
python -m pytest -q
```

Para regenerar mediciones, expedientes y este informe desde la raíz:

```bash
python -m experimentos.benchmark_cobertura_costos --repetitions 5 --seed 2026
python -m experimentos.benchmark_segunda_entrega --repetitions 5 --seed 2026
python -m experimentos.generar_evidencias_controles
python -m experimentos.generar_informe_g2
```

Los CSV completos están en `resultados/benchmark_cobertura_costos.csv` y `resultados/benchmark_segunda_entrega_g2.csv`. El reporte y los expedientes deben entregarse junto con la misma versión del código que los generó.

## Referencia

Khuller, S., Moss, A. y Naor, J. S. (1999). “The Budgeted Maximum Coverage Problem”. *Information Processing Letters*, 70(1), 39–45.
