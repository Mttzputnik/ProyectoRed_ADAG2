# G3 variante 2 — Presupuesto conjunto de auditoría y aceleración

## 1. Especificación disponible

El archivo `LEEME.md` identifica esta variante como un problema con un único presupuesto para auditar y acelerar. El JSON declara un presupuesto conjunto de 30, una cadena de diez etapas (E01→…→E10), seis categorías de riesgo y, por etapa, costo de auditoría, costo de aceleración y reducción de tiempo si se acelera.

El LEEME indica además que el voraz de auditoría cuesta más que la cobertura mínima y que, por tanto, deja menos presupuesto para la mochila. No especifica una ecuación objetivo completa ni un criterio alternativo de cobertura parcial.

## 2. Supuesto de modelado del equipo

Se adopta el siguiente procedimiento en dos fases:

1. **Auditoría:** cubrir todas las categorías de riesgo. Se calcula una solución voraz por nueva cobertura/costo y una solución exacta de costo mínimo.
2. **Aceleración:** descontar el costo de auditoría del presupuesto 30 y resolver una mochila 0/1 que maximiza la reducción total de duración con el presupuesto restante.

Como el flujo es una cadena secuencial, se supone que la duración total es la suma de las duraciones de las etapas y que acelerar varias etapas produce una reducción igual a la suma de sus reducciones individuales. La selección de auditoría y la selección de aceleración son decisiones independientes salvo por el presupuesto compartido; una misma etapa puede auditarse y acelerarse.

Esta formulación es una propuesta del equipo coherente con la descripción de los datos y el contraste voraz/mochila indicado en LEEME. No debe presentarse como una ecuación oficial del docente sin confirmación.

## 3. Formulación

Sean E el conjunto de etapas, R el conjunto de riesgos, (c_i^A) el costo de auditoría, (c_i^X) el costo de aceleración, (d_i) la reducción de tiempo, (a_{ir}=1) si la auditoría de i cubre r, y (B=30).

Variables binarias (y_i) (auditar) y (z_i) (acelerar):

[
egin{aligned}
minquad & sum_{iin E} c_i^A y_i\
	ext{sujeto a}quad &
sum_{iin E}a_{ir}y_igeq 1 &&orall rin R,\
& sum_{iin E}c_i^A y_i+sum_{iin E}c_i^X z_ileq B,\
& y_i,z_iin{0,1}.
end{aligned}
]

Una vez elegidas las auditorías, la fase de aceleración resuelve:

[
egin{aligned}
maxquad & sum_{iin E}d_i z_i\
	ext{sujeto a}quad &
sum_{iin E}c_i^X z_ileq B-sum_{iin E}c_i^A y_i,\
&z_iin{0,1}.
end{aligned}
]

El objetivo de auditoría mínimo maximiza el presupuesto que queda disponible para la mochila, dado que la cobertura total es obligatoria. La comparación voraz/exacta permite cuantificar el efecto de usar una heurística en la primera fase.

## 4. Algoritmos

### 4.1 Auditoría voraz

En cada paso se selecciona la etapa que maximiza:

[
rac{|R_isetminus C|}{c_i^A},
]

donde C es el conjunto de riesgos ya cubiertos. Se repite hasta cubrir los seis riesgos. Los empates se resuelven por mayor ganancia nueva, menor costo y orden original.

### 4.2 Auditoría exacta

Se enumeran los subconjuntos de auditorías y se conserva el de menor costo que cubra todos los riesgos. Es un verificador exponencial para la instancia pequeña.

### 4.3 Aceleración: mochila 0/1

Cada etapa puede acelerarse una sola vez. Se usa programación dinámica por presupuesto para maximizar la reducción de duración sin exceder el saldo que queda después de auditar.

## 5. Resultado de referencia para el JSON

Con los datos actuales:

| Estrategia | Auditorías | Costo auditoría | Aceleraciones | Costo aceleración | Reducción | Presupuesto usado |
|---|---|---:|---|---:|---:|---:|
| Voraz + mochila | E03, E01, E02 | 10 | E01, E02, E03, E04, E05 | 20 | 27 | 30 |
| Exacta + mochila | E01, E02 | 7 | E01, E02, E03, E04, E05, E06 | 23 | 31 | 30 |

La selección voraz cubre los seis riesgos, pero cuesta 3 unidades más en auditoría. Por eso deja 20 unidades para acelerar, mientras que la cobertura mínima deja 23. En esta instancia, la estrategia exacta obtiene cuatro unidades adicionales de reducción de tiempo (31 frente a 27).

## 6. Validaciones y límites

El módulo valida el caso y la variante, cantidades declaradas, presupuesto entero no negativo, identificadores únicos, importancias positivas, costos y reducciones positivos, referencias de riesgos y que todos los riesgos puedan cubrirse. También verifica que el flujo corresponda a una cadena que respeta el orden de las etapas.

El algoritmo exacto de cobertura enumera (2^{|E|}) subconjuntos. La mochila utiliza programación dinámica (O(|E|B)) en tiempo y (O(B)) estados de valor (con reconstrucción de selección). La implementación está pensada para los diez elementos de esta instancia.

La interpretación de cobertura total, suma de reducciones en cadena y posibilidad de auditar y acelerar la misma etapa son supuestos del equipo. Si el docente establece precedencias, solapamiento temporal, auditoría parcial o restricciones de incompatibilidad, el modelo debe modificarse.

## 7. Ejecución

```bash
python -m src.g3_variant2
python -m unittest discover -s tests -p "test_g3_variant2.py" -v
python -m unittest discover -s tests -v
```
