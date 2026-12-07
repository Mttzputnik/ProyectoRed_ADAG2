# Segunda entrega G2 — ADAG 2026-B

Este documento relaciona los requisitos específicos de G2 de la guía de segunda entrega con la implementación, los controles, los argumentos y la evidencia reproducible. La formalización y reducción de NP-dureza de la primera entrega se conservan.

## 1. Mapa de cumplimiento

| Requisito de la guía | Implementación / evidencia |
|---|---|
| V1: costos distintos; mejor entre greedy por utilidad/costo y mejor singleton | `budgeted_coverage_algorithm_a` en `algoritmos/variantes_cobertura_costos.py`; se informa cobertura, costo y traza A |
| V1: garantía (\frac12(1-1/e)) | Teorema de Khuller, Moss y Naor (1999), bajo hipótesis de Budgeted Maximum Coverage |
| V2: T rondas con fallas de probabilidad q | `algoritmos/politicas_gasto_rondas.py`, Bernoulli independiente por nodo y ronda, semilla fija |
| V2: gasto uniforme y concentrado al inicio | `budget_schedule`: uniforme (\lfloor B/T\rfloor); concentrado proporcional a (T-t+1) |
| V2: remanente se traslada | `remanente_trasladado` en cada traza; se acumula a la cuota siguiente |
| V2: cota de complejidad | Deducción en `analisis_teorico.md` y tabla de benchmark |
| V3 aditivo: greedy sigue siendo óptimo | Objetivo separable por nodo y marginales discretas no crecientes; prueba por intercambio |
| V3 competencia: control dos nodos | Fixture `datos/suministrados/control_competencia_dos_nodos.json` |
| V3 competencia: heurística alcanza 9 | `algoritmos/heuristica_competencia.py`, transferencia de bloques; prueba de aceptación |
| Evidencia: resultado, tiempo, traza y semilla | `algoritmos/controles_segunda_entrega.py` |
| Medición de cada pieza nueva en cinco tamaños | `experimentos/benchmark_segunda_entrega.py` |
| README, manual y UI | Comandos documentados; navegación «Controles segunda entrega» |

## 2. G2-V1 — cobertura con costos

La entrada contiene candidatos (i), conjuntos (S_i), costos positivos (c_i) y presupuesto (C). La función (f(A)=|\cup_{i\in A}S_i|) es monótona y submodular. El algoritmo A devuelve el mejor resultado entre greedy por razón ganancia marginal/costo y el mejor singleton factible. La garantía citada es (\frac12(1-1/e)) para Budgeted Maximum Coverage (Khuller, Moss y Naor, 1999); no se extiende al algoritmo B ni al greedy por razón aislado.

Con (N) candidatos y costo (\tau) por evaluación de marginal, el greedy examina a lo sumo (N) candidatos durante hasta (N) iteraciones: (O(N^2\tau)). La comparación con el mejor singleton cuesta (O(N\tau)). El algoritmo B enumera (O(N^3)) semillas de hasta tres candidatos y completa cada una con greedy: cota conservadora (O(N^5\tau)), limitada además por `max_seed_combinations`. El exacto enumera subconjuntos, con cota exponencial (O(2^N N\tau)).

## 3. G2-V2 — políticas de gasto en rondas con fallas

Cada nodo falla de forma independiente en cada ronda con probabilidad (q). Solo los nodos activos pueden ser seleccionados; se limita la selección a (k) por ronda. Las utilidades por nodo son discretamente cóncavas y se asigna el presupuesto mediante heap.

- **Uniforme:** cuota programada (b_t=\lfloor B/T\rfloor).
- **Concentrada:** cuota proporcional a (T-t+1), redondeada por mayores residuos para sumar (B).
- **Traslado:** la parte programada que no se consume se suma a la cuota de la ronda siguiente.
- **Reproducibilidad:** generador `random.Random(seed)`; la semilla y fallas realizadas quedan en la traza.

Sea (\tau) el costo de evaluar una ganancia marginal de cobertura. La selección voraz cuesta (O(Nk\tau)) por ronda; filtrar nodos y preparar filas de marginales cuesta (O(N)); heap de asignación cuesta (O(b'_t\log(N+1))). Sumando:
[
T_{V2}=O(T(Nk\tau+N)+B\log(N+1)),
]
que está acotada por la expresión solicitada (O(T(Nk\tau+N+B\log N))). La medición compara ambas políticas en (N=10,20,40,80,160), cuatro rondas, (q=0.2), cinco repeticiones y semillas derivadas del tamaño.

**Nota de interpretación:** la cuota uniforme deja sin programar inicialmente (B-T\lfloor B/T\rfloor); ese residuo se reporta como presupuesto final no gastado. El remanente de cada cuota sí se traslada entre rondas.

## 4. G2-V3 — interacciones en grafo

### 4.1 Aditivo

El objetivo implementado se reescribe:
[
F(x)=\sum_i u_i(x_i)+\gamma\sum_{(i,j)\in E}(h(x_i)+h(x_j))
=\sum_i[u_i(x_i)+\gamma\deg(i)h(x_i)].
]
Es separable. Si (u_i) y (h) son discretamente cóncavas y no decrecientes, la marginal combinada de cada nodo es no creciente. Por tanto, el greedy de la Parte 1 que toma la mayor marginal disponible es óptimo por intercambio. La conclusión depende de esta formulación aditiva explícita.

### 4.2 Competencia

El fixture oficial contiene (A,B), una arista (A-B), (\gamma=1), (B=2), (u_A=(0,6,7)) y (u_B=(0,5,9)). El voraz debe devolver ((2,0)), utilidad 7; el óptimo ((0,2)), utilidad 9. La heurística parte del voraz y explora traslados de bloques entre pares de nodos; acepta la mejor mejora estricta. En el control transfiere dos unidades de A a B y llega a 9. No se declara garantía de aproximación universal.

Para (N) nodos, (M) aristas y presupuesto (B), evaluar el objetivo desde cero cuesta (O(N+M)). Una iteración explora (O(N^2B)) transferencias y el límite es (I\le BN^2), por lo que la cota conservadora es (O(B^2N^4(N+M))). El tiempo real se mide en cinco tamaños y se reporta junto con la disponibilidad de la referencia exacta.

## 5. Comandos de ejecución y aceptación

Desde la raíz del repositorio:

```bash
# Controles oficiales: JSON con resultado, tiempo, semilla y traza
python -m algoritmos.controles_segunda_entrega

# Control de competencia de dos nodos
python -m unittest pruebas.test_segunda_entrega_g2.SecondDeliveryG2Tests.test_v3_official_competition_control -v

# Pruebas de aceptación y suite completa
python -m unittest pruebas.test_segunda_entrega_g2 -v
python -m unittest discover -s pruebas -v
python -m pytest -q

# Benchmarks V2/V3: cinco tamaños y cinco repeticiones
python -m experimentos.benchmark_segunda_entrega --repetitions 5 --seed 2026

# Benchmark V1: cinco tamaños
python -m experimentos.benchmark_cobertura_costos --repetitions 5 --seed 2026

# Interfaz
streamlit run interfaz/aplicacion.py
```

Los controles se guardan en `resultados/controles_segunda_entrega/`; el benchmark en `resultados/benchmark_segunda_entrega_g2.csv`. Los tiempos son dependientes del equipo y deben generarse en el computador usado para presentar. La evidencia no debe editarse manualmente.

## 6. Referencias

- Khuller, S., Moss, A. y Naor, J. S. (1999). “The Budgeted Maximum Coverage Problem”. *Information Processing Letters*, 70(1), 39–45.
- Nemhauser, G. L., Wolsey, L. A. y Fisher, M. L. (1978). “An analysis of approximations for maximizing submodular set functions—I”. *Mathematical Programming*, 14, 265–294. Referencia de la garantía clásica para Maximum Coverage con cardinalidad en la primera entrega.


### Ejecución individual de cada control

```bash
# V1: garantía de algoritmo A contra la referencia exacta
python -m unittest pruebas.test_segunda_entrega_g2.SecondDeliveryG2Tests.test_v1_algorithm_a_has_required_bound_on_supplied_instance -v

# V2: compara ambas políticas, fallas reproducibles y restricciones
python -m unittest pruebas.test_segunda_entrega_g2.SecondDeliveryG2Tests.test_v2_policies_are_reproducible_and_feasible -v

# V3: control oficial de competencia (voraz 7, heurística 9, óptimo 9)
python -m unittest pruebas.test_segunda_entrega_g2.SecondDeliveryG2Tests.test_v3_official_competition_control -v
```

Para generar simultáneamente todos los expedientes con duración y traza, ejecutar además `python -m algoritmos.controles_segunda_entrega`.
