# G2-V3: modelo de interacción en grafo

## 1. Estado de la especificación

El caso administrado de G2-V3 contiene dos escenarios, **aditivo** y **competencia**, sobre un grafo no dirigido. Sin embargo, los datos de referencia no determinan por completo las ecuaciones de utilidad. Las fórmulas de este documento son, por tanto, **supuestos de modelado del equipo**, no fórmulas oficiales atribuidas al docente.

## 2. Notación y restricciones

- (V): conjunto de nodos.
- (E): aristas no dirigidas, sin lazos ni duplicados.
- (N(i)): vecinos del nodo (i).
- (x_iinmathbb Z_{ge0}): unidades asignadas al nodo (i).
- (c_i): capacidad del nodo (i).
- (u_i(x_i)): utilidad definida por la tabla del caso.
- (B): presupuesto global máximo.
- (gammage0): intensidad de interacción.

Las restricciones comunes son:

[
0le x_ile c_i,qquad sum_{iin V}x_ile B.
]

Se interpreta (B) como un máximo y no como una obligación de gastar todas las unidades. Las tablas deben ser no decrecientes y discretamente cóncavas: sus ganancias marginales no aumentan.

## 3. Escenario aditivo

### Supuesto adoptado

El equipo interpreta (h(x_j)) como influencia positiva que el nodo (j) transmite a cada vecino. La utilidad local del nodo (i) se define como:

[
U_i(mathbf{x})=u_i(x_i)+gammasum_{jin N(i)}h(x_j).
]

Al sumar sobre todos los nodos:

[
F_A(mathbf{x})=sum_{iin V}u_i(x_i)
+gammasum_{iin V}d_i h(x_i),
]

donde (d_i=|N(i)|).

La función es separable por nodo. La ganancia marginal de una unidad adicional para (i) es:

[
Delta_i(x_i)=u_i(x_i+1)-u_i(x_i)
+gamma d_i[h(x_i+1)-h(x_i)].
]

Si las tablas (u_i) y (h) son discretamente cóncavas y (gammage0), las marginales resultantes son no crecientes. Por el argumento de intercambio del reparto discreto, el voraz de máxima marginal es óptimo para este modelo.

## 4. Escenario de competencia

### Supuesto adoptado

El equipo modela el solapamiento entre vecinos restando una penalización por cada arista:

[
F_C(mathbf{x})=
sum_{iin V}u_i(x_i)
-gammasum_{(i,j)in E}min(u_i(x_i),u_j(x_j)).
]

Cada arista se cuenta una vez y, al no existir pesos específicos en el caso, todas tienen peso unitario. Es una decisión de modelado; no es la única función de competencia posible.

La ganancia marginal se evalúa sobre la función conjunta completa porque aumentar la asignación de un nodo puede cambiar las penalizaciones de varias aristas. El voraz detiene la asignación cuando no encuentra un incremento estrictamente positivo.

## 5. Algoritmos

**Voraz:** comienza con (x_i=0). Para cada unidad disponible, evalúa el aumento de utilidad conjunta que produciría asignarla a cada nodo con capacidad. Escoge el mayor aumento positivo. Termina al agotar el presupuesto o cuando ningún incremento es positivo.

**Exacto:** enumera los vectores enteros que satisfacen capacidades y presupuesto y conserva el de mayor utilidad. Es una referencia para instancias pequeñas.

## 6. Complejidad

Sea:

[
C=prod_{i=1}^{N}(min(c_i,B)+1),
]

una cota superior simple del número de vectores de asignación.

- Evaluar una asignación cuesta (O(N+|E|)).
- El exacto cuesta (O(C(N+|E|))) tiempo.
- El voraz directo realiza como máximo (B) iteraciones, prueba hasta (N) nodos y reevalúa la función conjunta: (O(BN(N+|E|))).
- El grafo y el vector de asignación requieren (O(N+|E|)) espacio, sin contar entrada y estructuras auxiliares de enumeración.

## 7. Garantías y límites

- Para el escenario aditivo propuesto, la separabilidad y concavidad discreta permiten demostrar la optimalidad del voraz.
- Para competencia no se afirma optimalidad ni una razón de aproximación para el voraz.
- La garantía (1-1/e) de Maximum Coverage no se transfiere automáticamente a una función con interacciones en aristas.
- Las verificaciones revisan estructura del grafo, capacidades, presupuesto, monotonicidad y concavidad de las tablas.
- Los resultados del caso administrado son resultados del modelo propuesto por el equipo y no deben presentarse como una reconstrucción oficial de ecuaciones ausentes.

## 8. Archivos relacionados

- Implementación: `algoritmos/optimizacion_interacciones_grafo.py`.
- Pruebas: `pruebas/test_interacciones_grafo.py`.
- Datos: `datos/suministrados/interacciones_grafo.json`.
- Ejecutar: `python -m algoritmos.ejecutor_casos datos/suministrados/interacciones_grafo.json`.
- Pruebas: `python -m unittest pruebas.test_interacciones_grafo -v`.
