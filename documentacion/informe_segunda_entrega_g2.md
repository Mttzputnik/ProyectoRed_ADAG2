    # Informe de segunda entrega — G2 · ADAG 2026-B

    ## Equipo

    | Integrante | Código |
    |---|---:|
    | Mateo Andrés Fracica Calderón | 11419 |
    | Andrés Felipe Ríos Castaño | 31381 |

## Alcance

Este informe reúne implementación, análisis teórico, garantías o contraejemplos y mediciones de G2-V1, G2-V2 y G2-V3. Las entradas y evidencias reproducibles se mantienen en el repositorio. La formalización y reducción de NP-dureza de la primera entrega no se modifican.

## Protocolo experimental

- Versión de Python registrada: 3.15.2.
- Plataforma registrada: Windows-10-10.0.19045-SP0.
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

| N | |U| | Algoritmo | Mediana (ms) | Escala T(N), τ=1 | ms/T-proxy | Cota | Cobertura | Cobertura/exacto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 8 | 48 | Algoritmo A | 0.096 | 64 | 0.0015 | O(N^2*tau) | 34 | 1 |
| 8 | 48 | Algoritmo B | 2.266 | 32,768 | 6.91e-05 | O(N^5*tau) | 34 | 1 |
| 8 | 48 | Referencia exacta | 0.583 | 2,048 | 0.000285 | O(2^N*N*tau) | 34 | 1 |
| 8 | 48 | Voraz por razón | 0.089 | 64 | 0.00139 | O(N^2*tau) | 34 | 1 |
| 10 | 60 | Algoritmo A | 0.185 | 100 | 0.00185 | O(N^2*tau) | 41 | 1 |
| 10 | 60 | Algoritmo B | 16.769 | 100,000 | 0.000168 | O(N^5*tau) | 41 | 1 |
| 10 | 60 | Referencia exacta | 5.707 | 10,240 | 0.000557 | O(2^N*N*tau) | 41 | 1 |
| 10 | 60 | Voraz por razón | 0.161 | 100 | 0.00161 | O(N^2*tau) | 41 | 1 |
| 12 | 72 | Algoritmo A | 0.263 | 144 | 0.00183 | O(N^2*tau) | 61 | 0.9839 |
| 12 | 72 | Algoritmo B | 93.117 | 248,832 | 0.000374 | O(N^5*tau) | 62 | 1 |
| 12 | 72 | Referencia exacta | 16.276 | 49,152 | 0.000331 | O(2^N*N*tau) | 62 | 1 |
| 12 | 72 | Voraz por razón | 0.223 | 144 | 0.00155 | O(N^2*tau) | 61 | 0.9839 |
| 14 | 84 | Algoritmo A | 0.224 | 196 | 0.00114 | O(N^2*tau) | 68 | 1 |
| 14 | 84 | Algoritmo B | 142.130 | 537,824 | 0.000264 | O(N^5*tau) | 68 | 1 |
| 14 | 84 | Referencia exacta | 114.656 | 229,376 | 0.0005 | O(2^N*N*tau) | 68 | 1 |
| 14 | 84 | Voraz por razón | 0.480 | 196 | 0.00245 | O(N^2*tau) | 68 | 1 |
| 16 | 96 | Algoritmo A | 0.270 | 256 | 0.00106 | O(N^2*tau) | 83 | 1 |
| 16 | 96 | Algoritmo B | 331.256 | 1,048,576 | 0.000316 | O(N^5*tau) | 83 | 1 |
| 16 | 96 | Referencia exacta | 604.486 | 1,048,576 | 0.000576 | O(2^N*N*tau) | 83 | 1 |
| 16 | 96 | Voraz por razón | 0.492 | 256 | 0.00192 | O(N^2*tau) | 83 | 1 |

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
| 10 | 4 | 5 | 20 | Concentrado al inicio | 1.339 | 309.189 | 0.00433 | 187 |
| 10 | 4 | 5 | 20 | Uniforme | 0.920 | 309.189 | 0.00298 | 181 |
| 20 | 4 | 10 | 40 | Concentrado al inicio | 2.241 | 1,055.693 | 0.00212 | 369 |
| 20 | 4 | 10 | 40 | Uniforme | 2.212 | 1,055.693 | 0.0021 | 375 |
| 40 | 4 | 20 | 80 | Concentrado al inicio | 3.426 | 3,788.604 | 0.000904 | 755 |
| 40 | 4 | 20 | 80 | Uniforme | 9.508 | 3,788.604 | 0.00251 | 758 |
| 80 | 4 | 40 | 160 | Concentrado al inicio | 10.285 | 14,134.376 | 0.000728 | 1,546 |
| 80 | 4 | 40 | 160 | Uniforme | 11.697 | 14,134.376 | 0.000828 | 1,483 |
| 160 | 4 | 80 | 320 | Concentrado al inicio | 45.588 | 54,185.893 | 0.000841 | 2,953 |
| 160 | 4 | 80 | 320 | Uniforme | 44.239 | 54,185.893 | 0.000816 | 2,828 |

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
| aditivo | 4 | 2 | Referencia exacta | 0.363 | 486 | 0.000747 | O(S*(N+M)) | 44 | 1 | sí |
| aditivo | 4 | 2 | Voraz | 0.134 | 96 | 0.0014 | O(B*N*(N+M)) | 44 | 1 | sí |
| competencia | 4 | 2 | Referencia exacta | 0.259 | 486 | 0.000534 | O(S*(N+M)) | 38 | 1 | sí |
| competencia | 4 | 2 | Voraz | 0.096 | 96 | 0.000996 | O(B*N*(N+M)) | 38 | 1 | sí |
| competencia | 4 | 2 | Búsqueda local | 0.153 | 24,576 | 6.24e-06 | O(B^2*N^4*(N+M)) | 38 | 1 | sí |
| aditivo | 6 | 5 | Referencia exacta | 5.447 | 8,019 | 0.000679 | O(S*(N+M)) | 73.500 | 1 | sí |
| aditivo | 6 | 5 | Voraz | 0.310 | 396 | 0.000782 | O(B*N*(N+M)) | 73.500 | 1 | sí |
| competencia | 6 | 5 | Referencia exacta | 2.920 | 8,019 | 0.000364 | O(S*(N+M)) | 57 | 1 | sí |
| competencia | 6 | 5 | Voraz | 0.198 | 396 | 0.000499 | O(B*N*(N+M)) | 57 | 1 | sí |
| competencia | 6 | 5 | Búsqueda local | 0.338 | 513,216 | 6.58e-07 | O(B^2*N^4*(N+M)) | 57 | 1 | sí |
| aditivo | 8 | 10 | Referencia exacta | 82.849 | 118,098 | 0.000702 | O(S*(N+M)) | 97 | 1 | sí |
| aditivo | 8 | 10 | Voraz | 0.491 | 1,152 | 0.000426 | O(B*N*(N+M)) | 97 | 1 | sí |
| competencia | 8 | 10 | Referencia exacta | 72.232 | 118,098 | 0.000612 | O(S*(N+M)) | 62.500 | 1 | sí |
| competencia | 8 | 10 | Voraz | 0.480 | 1,152 | 0.000416 | O(B*N*(N+M)) | 62.500 | 1 | sí |
| competencia | 8 | 10 | Búsqueda local | 0.867 | 4,718,592 | 1.84e-07 | O(B^2*N^4*(N+M)) | 62.500 | 1 | sí |
| aditivo | 10 | 16 | Referencia exacta | 932.812 | 1,535,274 | 0.000608 | O(S*(N+M)) | 154 | 1 | sí |
| aditivo | 10 | 16 | Voraz | 1.621 | 2,600 | 0.000624 | O(B*N*(N+M)) | 154 | 1 | sí |
| competencia | 10 | 16 | Referencia exacta | 829.180 | 1,535,274 | 0.00054 | O(S*(N+M)) | 95 | 1 | sí |
| competencia | 10 | 16 | Voraz | 0.885 | 2,600 | 0.000341 | O(B*N*(N+M)) | 95 | 1 | sí |
| competencia | 10 | 16 | Búsqueda local | 1.429 | 26,000,000 | 5.49e-08 | O(B^2*N^4*(N+M)) | 95 | 1 | sí |
| aditivo | 12 | 23 | Voraz | 1.682 | 5,040 | 0.000334 | O(B*N*(N+M)) | 212 | — | no |
| competencia | 12 | 23 | Voraz | 1.566 | 5,040 | 0.000311 | O(B*N*(N+M)) | 98.500 | — | no |
| competencia | 12 | 23 | Búsqueda local | 4.985 | 104,509,440 | 4.77e-08 | O(B^2*N^4*(N+M)) | 106.500 | — | no |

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
