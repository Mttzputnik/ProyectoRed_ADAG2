# G3 variante 1 — Auditoría ponderada por costo

## 1. Especificación disponible

El archivo \`data/segundaEntrega/LEEME.md\` indica que cada etapa tiene una interacción de auditoría. El costo está en \`costo_auditoria\` y los riesgos cubiertos en \`riesgos_cubiertos_auditoria_completa\`. El campo \`variaciones_auditoria\` repite esa información y no representa una segunda interacción. Para esta variante no se usan duración ni flujo.

El JSON contiene 10 etapas, 8 categorías de riesgo, el costo de cada auditoría y la importancia de cada riesgo. **No contiene un presupuesto máximo de auditoría ni define explícitamente el objetivo matemático**. El campo \`presupuesto_aceleracion_B\` corresponde a aceleración y vale cero; no se interpreta como presupuesto de auditoría.

## 2. Supuesto adoptado por el equipo

Se interpreta G3-V1 como un problema de **Weighted Set Cover (cobertura ponderada de conjuntos con costo mínimo)**: seleccionar un conjunto de auditorías cuyo costo total sea mínimo y que cubra todas las categorías de riesgo.

Esta es una formalización propuesta para poder resolver los datos disponibles. No debe presentarse como una ecuación oficial del docente mientras el enunciado no la confirme.

## 3. Formulación

Sean:

- \(E\): conjunto de etapas/auditorías.
- \(R\): conjunto de categorías de riesgo.
- \(c_i>0\): costo de auditar la etapa \(i\).
- \(w_r>0\): importancia de la categoría de riesgo \(r\).
- \(a_{ir}=1\) si la auditoría \(i\) cubre el riesgo \(r\), y 0 en otro caso.
- \(x_i\in\{0,1\}\): decisión de auditar la etapa \(i\).

El modelo es:

\[
\begin{aligned}
\min\quad & \sum_{i\in E}c_i x_i\\
\text{sujeto\ a}\quad &
\sum_{i\in E}a_{ir}x_i\geq 1
&&\forall r\in R,\\
&x_i\in\{0,1\}
&&\forall i\in E.
\end{aligned}
\]

La importancia \(w_r\) se usa para ponderar la ganancia marginal de la heurística. La restricción de cobertura completa exige cubrir cada riesgo, independientemente de su peso. Si el objetivo docente fuera permitir riesgos sin cubrir o fijar un presupuesto de auditoría, sería otro modelo y se necesitaría esa condición en el enunciado o en los datos.

## 4. Algoritmos

### 4.1 Voraz por importancia nueva / costo

En cada iteración se calcula, para cada auditoría no seleccionada:

\[
\Delta(i\mid C)=\sum_{r\in R_i\setminus C}w_r,
\qquad
\rho_i=\frac{\Delta(i\mid C)}{c_i},
\]

donde \(C\) es el conjunto de riesgos ya cubiertos y \(R_i\) son los riesgos cubiertos por la etapa \(i\).

Se selecciona la etapa factible con mayor \(\rho_i\), se actualiza la cobertura y se repite hasta cubrir todos los riesgos. Los empates se resuelven de forma determinista: mayor ganancia ponderada, menor costo y orden original de las etapas.

La heurística es la regla clásica de selección por nueva cobertura ponderada por unidad de costo. No se atribuye una garantía concreta de aproximación en este documento sin fijar y demostrar el teorema aplicable a la variante implementada.

### 4.2 Referencia exacta

Para los diez candidatos del JSON se enumeran todos los subconjuntos de etapas y se conserva el subconjunto de menor costo que cubre todos los riesgos. La enumeración tiene \(2^{|E|}\) subconjuntos; es adecuada para esta instancia pequeña, no para escalar a cientos de etapas.

## 5. Resultado de referencia para el JSON

Con las importancias actuales (todas iguales a 1):

| Método | Etapas seleccionadas | Costo total | Riesgos cubiertos |
|---|---|---:|---:|
| Voraz | E03, E10, E01, E09 | 16 | 8/8 |
| Exacto | E01, E05, E06 | 13 | 8/8 |

El voraz cubre todos los riesgos, pero no alcanza el costo óptimo de la enumeración exacta para esta instancia.

## 6. Validaciones

El módulo valida:

- variante, cantidad e identificadores de etapas y riesgos;
- importancia positiva y finita de cada riesgo;
- costo de auditoría entero positivo;
- identificadores de riesgos cubiertos, sin duplicados ni referencias desconocidas;
- que cada riesgo aparezca en al menos una auditoría.

No valida ni utiliza duración, flujo o aceleración, conforme a la descripción de G3-V1 en el LEEME.

## 7. Complejidad

Sean \(n=|E|\), \(m=|R|\) e \(I=\sum_i|R_i|\).

- Validación: \(O(n+m+I)\).
- Voraz directo: hasta \(n\) iteraciones; en cada iteración evalúa hasta \(n\) auditorías y sus riesgos, con cota conservadora \(O(nI)\).
- Exacto: \(O(2^n(n+m+I))\) como cota simple al evaluar cada subconjunto y su cobertura.

La solución exacta se incluye como oráculo de comparación para el JSON pequeño.

## 8. Ejecución

Desde la raíz del repositorio:

\`\`\`bash
python -m src.g3_variant1
python -m unittest discover -s tests -p "test_g3_variant1.py" -v
\`\`\`

Para ejecutar otra entrada:

\`\`\`bash
python -m src.g3_variant1 ruta/al/archivo.json
\`\`\`

## 9. Límite de interpretación

La documentación del curso disponible no declara expresamente que todos los riesgos deban cubrirse ni proporciona un presupuesto de auditoría para G3-V1. La cobertura total con costo mínimo es, por tanto, un supuesto explícito del equipo. Debe confirmarse con el docente si existe una especificación adicional.
