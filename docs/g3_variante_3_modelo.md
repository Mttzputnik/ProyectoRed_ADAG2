# G3 variante 3 — Aceleración de un proyecto paralelo

## 1. Datos disponibles

El JSON declara diez etapas, presupuesto de aceleración B=20, duración normal, costo de aceleración y reducción de tiempo por etapa. El flujo abre tres ramas desde E01 y las reúne en E10:

- Rama 1: E01 → E02 → E03 → E04 → E10.
- Rama 2: E01 → E05 → E06 → E07 → E10.
- Rama 3: E01 → E08 → E09 → E10.

El LEEME caracteriza esta variante como “paralelo sin cruce” y especifica que la auditoría no se utiliza.

## 2. Supuesto de modelado del equipo

Se propone minimizar la duración total del proyecto, entendida como la duración del camino crítico. Las etapas de una misma rama se ejecutan secuencialmente y las ramas en paralelo. E01 y E10 son comunes a los tres caminos. Cada etapa puede acelerarse como máximo una vez; consume su costo completo y reduce su duración en el valor indicado.

El JSON y el LEEME no escriben explícitamente la función objetivo ni formalizan la duración del proyecto. La interpretación de camino crítico y la reducción independiente por etapa son supuestos del equipo, no ecuaciones oficiales del docente.

## 3. Formulación

Sea E el conjunto de etapas, P el conjunto de caminos fuente-destino, d_i la duración normal, r_i la reducción, c_i el costo, B=20 y x_i binaria para decidir acelerar i.

Duración ajustada: d_i(x_i)=d_i-r_i x_i.

Minimizar T sujeto a:

- T ≥ suma de (d_i-r_i x_i) para cada camino p en P.
- suma de c_i x_i ≤ B.
- x_i ∈ {0,1} para cada etapa.

La función objetivo minimiza el máximo de las duraciones de las ramas, no la suma de todas las etapas del grafo.

## 4. Algoritmos

### 4.1 Voraz por reducción marginal del camino crítico

En cada iteración se simula la aceleración de cada etapa factible y se calcula Δ_i = T_actual - T_si_acelero_i. Se elige la etapa con mayor cociente Δ_i/c_i. Después de cada decisión se recalculan las ramas, pues una puede dejar de ser crítica y otra convertirse en cuello de botella. Termina cuando ninguna aceleración individual factible reduce el makespan.

Es una heurística; no se le atribuye garantía de optimalidad.

### 4.2 Búsqueda exacta

Con diez etapas hay 2^10=1024 subconjuntos. Se enumeran todos, se descartan los que superan el presupuesto y se conserva el que minimiza la duración del camino crítico. Los empates se resuelven por menor costo, cantidad y orden determinista de etapas. Es una referencia para este archivo pequeño, no un método escalable.

## 5. Resultado de referencia

| Rama | Etapas | Duración sin acelerar |
|---|---|---:|
| 1 | E01–E02–E03–E04–E10 | 69 |
| 2 | E01–E05–E06–E07–E10 | 65 |
| 3 | E01–E08–E09–E10 | 49 |

La duración inicial es 69, determinada por la rama 1.

| Estrategia | Etapas aceleradas | Costo | Duraciones de ramas | Duración del proyecto |
|---|---|---:|---|---:|
| Voraz | E01, E03, E10 | 15 | 52, 52, 36 | 52 |
| Exacta | E01, E02, E07, E10 | 19 | 48, 48, 36 | 48 |

La solución exacta reduce la duración de 69 a 48 (21 unidades) con 19 unidades de presupuesto. Las ramas 1 y 2 quedan empatadas como caminos críticos. El voraz no alcanza el óptimo en esta instancia.

## 6. Validaciones y complejidad

El módulo valida variante, presupuesto, cantidades, identificadores, costos/duraciones/reducciones positivos, reducción menor que duración, referencias de flujo, aristas duplicadas, fuente y destino únicos, ausencia de ciclos y pertenencia de todas las etapas a un camino. También comprueba que las ramas solo compartan inicio y final, según “paralelo sin cruce”.

La búsqueda exacta evalúa 2^|E| subconjuntos y calcula la duración de sus caminos. Su costo es exponencial en el número de etapas.

## 7. Ejecución

```bash
python -m src.g3_variant3
python -m src.g3_variant3 data/segundaEntrega/g3/variante_3.json
python -m unittest discover -s tests -p "test_g3_variant3.py" -v
python -m unittest discover -s tests -v
```

**Advertencia académica:** confirmar con el docente que la duración del proyecto se interpreta como el máximo de los caminos paralelos y que las reducciones por etapa son independientes. Si existen restricciones adicionales de recursos, precedencia o solapamiento, el modelo debe ajustarse.
