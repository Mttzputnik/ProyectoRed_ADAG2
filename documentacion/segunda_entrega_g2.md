# Segunda entrega G2 — ADAG 2026-B

Este documento relaciona los requisitos específicos de G2 de la guía de segunda entrega con la implementación, las pruebas de regresión y los benchmarks reproducibles. La formalización y reducción de NP-dureza de la primera entrega se conservan.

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
| V3 competencia: control dos nodos | Fixture ejecutable `datos/suministrados/control_competencia_dos_nodos.json`; CLI y Streamlit reconocen el contrato `control_g2_v3_competencia` |
| V3 competencia: heurística alcanza 9 | `algoritmos/heuristica_competencia.py`, transferencia de bloques; prueba de aceptación |
| Pruebas de regresión | `pruebas/test_variantes_cobertura_costos.py`, `pruebas/test_optimizacion_rondas_fallas.py` y `pruebas/test_interacciones_grafo.py` |
| Medición de V2 y los modelos aditivo y de competencia de V3 en cinco tamaños | `experimentos/benchmark_segunda_entrega.py` |
| README, manual y UI | Comandos documentados; casos G2 accesibles desde «Ejecutar caso» en Streamlit |

## 2. G2-V1 — cobertura con costos

La entrada contiene candidatos (i), conjuntos (S_i), costos positivos (c_i) y presupuesto (C). La función (f(A)=|\cup_{i\in A}S_i|) es monótona y submodular. El algoritmo A devuelve el mejor resultado entre greedy por razón ganancia marginal/costo y el mejor singleton factible. La garantía citada es (\frac12(1-1/e)) para Budgeted Maximum Coverage (Khuller, Moss y Naor, 1999); no se extiende al algoritmo B ni al greedy por razón aislado.

Con (N) candidatos y costo (\tau) por evaluación de marginal, el greedy examina a lo sumo (N) candidatos durante hasta (N) iteraciones: (O(N^2\tau)). La comparación con el mejor singleton cuesta (O(N\tau)). El algoritmo B enumera (O(N^3)) semillas de hasta tres candidatos y completa cada una con greedy: cota conservadora (O(N^5\tau)), limitada además por `max_seed_combinations`. El exacto enumera subconjuntos, con cota exponencial (O(2^N N\tau)).

## 3. G2-V2 — políticas de gasto en rondas con fallas

Cada nodo falla de forma independiente en cada ronda con probabilidad (q). Solo los nodos activos pueden ser seleccionados; se limita la selección a (k) por ronda. Las utilidades por nodo son discretamente cóncavas y se asigna el presupuesto mediante heap.

- **Uniforme:** cuota programada (b_t=\lfloor B/T\rfloor).
- **Concentrada:** cuota proporcional a (T-t+1), redondeada por mayores residuos para sumar (B).
- **Traslado:** la parte programada que no se consume se suma a la cuota de la ronda siguiente.
- **Residuo uniforme no programado:** (R=B-T\lfloor B/T\rfloor) no forma parte de ninguna cuota y no se traslada. Se informa explícitamente como `unprogrammed_budget` y `presupuesto_no_programado`; el campo `budget_remaining` incluye ese residuo y cualquier remanente de la última cuota.
- **Reproducibilidad:** generador `random.Random(seed)`; la semilla y fallas realizadas quedan en la traza.

Sea (\tau) el costo de evaluar una ganancia marginal de cobertura. La selección voraz cuesta (O(Nk\tau)) por ronda; filtrar nodos y preparar filas de marginales cuesta (O(N)); heap de asignación cuesta (O(b'_t\log(N+1))). Sumando:
[
T_{V2}=O(T(Nk\tau+N)+B\log(N+1)),
]
que está acotada por la expresión solicitada (O(T(Nk\tau+N+B\log N))). La medición compara ambas políticas en (N=10,20,40,80,160), cuatro rondas, (q=0.2), cinco repeticiones y semillas derivadas del tamaño. Se registra una escala del término principal de T(N), normalizada con (\tau=1), junto con los tiempos observados.

**Nota de interpretación:** para B=16 y T=3 se programan cuotas (5,5,5) y queda R=1 sin programar. Si no se gasta ninguna cuota, se trasladan 15 unidades hasta la última ronda, mientras que la unidad restante no se programa; el saldo final es 16 y queda desglosado como 15 trasladadas + 1 no programada. Para la política concentrada, las cuotas suman B y no hay residuo inicial no programado.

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

Para (N) nodos, (M) aristas y presupuesto (B), evaluar el objetivo desde cero cuesta (O(N+M)). Una iteración explora (O(N^2B)) transferencias y el límite es (I\le BN^2), por lo que la cota conservadora es (O(B^2N^4(N+M))). El tiempo real de los modelos aditivo y de competencia se mide en cinco tamaños y se reporta junto con la escala T(N) y la disponibilidad de la referencia exacta.

## 5. Pruebas y comandos de ejecución

Desde la raíz del repositorio, ejecutar las pruebas de regresión por variante:

```bash
# V1: cobertura con costos
python -m unittest pruebas.test_variantes_cobertura_costos -v

# V2: optimización por rondas y políticas de gasto
python -m unittest pruebas.test_optimizacion_rondas_fallas -v

# V3: interacciones aditivas y competencia, incluida la búsqueda local
python -m unittest pruebas.test_interacciones_grafo -v

# Suite completa
python -m unittest discover -s pruebas -v
python -m pytest -q
```

Generar las mediciones en al menos cinco tamaños y cinco repeticiones:

```bash
# V1
python -m experimentos.benchmark_cobertura_costos --repetitions 5 --seed 2026

# V2 y V3
python -m experimentos.benchmark_segunda_entrega --repetitions 5 --seed 2026

# Informe consolidado con resultados de ambos CSV
python -m experimentos.generar_informe_g2

# Interfaz integrada
streamlit run interfaz/aplicacion.py
```

El informe único se genera en `documentacion/informe_segunda_entrega_g2.md`; incluye las mediciones de estos CSV y contrasta los tiempos con escalas del término principal de T(N). Los tiempos dependen del equipo y deben generarse en el computador usado para presentar. Las pruebas comprueban regresiones conocidas; los benchmarks aportan mediciones experimentales y no sustituyen las demostraciones teóricas.

La ejecución de instancias se realiza con `algoritmos.ejecutor_casos` o desde «Ejecutar caso» en Streamlit. Se eliminó el ejecutor conjunto de controles y su página independiente; las implementaciones de V1, V2 y V3 y sus benchmarks permanecen.

El fixture aislado de competencia se ejecuta de extremo a extremo, sin reconstruirlo en Python:

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/control_competencia_dos_nodos.json
```

Para generar los expedientes de sustentación de V1, las políticas uniforme y concentrada de V2 (con semilla 2026 y un caso adicional con residuo), y el control de V3:

```bash
python -m experimentos.generar_evidencias_controles
```

Cada expediente se guarda por separado en `resultados/controles_g2/` e incluye entrada, resultado, verificación independiente, trazas y metadatos. Estos expedientes y los CSV se incluyen en el artefacto de CI `entrega-g2`.

## 6. Referencias

- Khuller, S., Moss, A. y Naor, J. S. (1999). “The Budgeted Maximum Coverage Problem”. *Information Processing Letters*, 70(1), 39–45.
- Nemhauser, G. L., Wolsey, L. A. y Fisher, M. L. (1978). “An analysis of approximations for maximizing submodular set functions—I”. *Mathematical Programming*, 14, 265–294. Referencia de la garantía clásica para Maximum Coverage con cardinalidad en la primera entrega.
