# Guía de estudio y sustentación — ProyectoRed_ADAG2

Esta guía sirve para defender la formulación, justificar los algoritmos y distinguir los resultados demostrados de los supuestos de implementación. Está escrita para los contratos y comandos reales de este repositorio.

## 1. Explicación del proyecto en un minuto

El proyecto estudia decisiones de selección de nodos y asignación de presupuesto discreto en redes. La entrada se entrega como JSON. El ejecutor identifica el contrato mediante el campo raíz `caso`, valida la estructura, invoca el algoritmo correspondiente, verifica la solución de forma independiente y conserva un expediente de evidencia.

Los modelos G2 principales son V1 (cobertura con costos de participación), V2 (asignación conjunta por rondas con fallas) y V3 (interacción aditiva y competencia). Existen además modelos vecinales experimentales separados; no sustituyen silenciosamente los contratos G2 originales.

## 2. Cómo ejecutar un caso nuevo

Desde la raíz del repositorio:

```bash
python -m algoritmos.ejecutor_casos ruta/al/caso.json
```

El ejecutor reconoce el tipo de caso en el JSON. Para guardar una copia adicional:

```bash
python -m algoritmos.ejecutor_casos ruta/al/caso.json --output resultados/mi_resultado.json
```

Para inspeccionar los argumentos disponibles:

```bash
python -m algoritmos.ejecutor_casos --help
```

La interfaz permite cargar un archivo JSON desde el navegador:

```bash
streamlit run interfaz/aplicacion.py
```

No se debe cambiar manualmente el código para cada JSON. Sí debe respetarse el contrato de la variante: cada modelo tiene campos y reglas de validación propios.

## 3. Qué ocurre durante una ejecución

1. Se lee el JSON original y se conserva sin mutarlo como evidencia.
2. Se identifica el contrato mediante `caso`.
3. Se validan los parámetros, nodos, capacidades, presupuestos y aristas.
4. Se ejecuta la heurística y, cuando el tamaño lo permite, la referencia exacta.
5. Se recalculan de forma independiente restricciones y objetivos.
6. Se guardan resultado, trazas, verificación, metadatos y copia de entrada en `resultados/ejecuciones/`.

La verificación independiente comprueba la factibilidad y consistencia según las reglas implementadas; no convierte por sí sola una heurística en óptimo global.

## 4. Algoritmos y garantías que se deben distinguir

| Componente | Idea central | Qué se puede afirmar |
|---|---|---|
| Reparto discreto separable | Max-heap de ganancias marginales | Es óptimo si las utilidades son discretamente cóncavas y se cumplen las hipótesis del modelo. |
| Maximum Coverage | Greedy por ganancia marginal | Tiene cota (1-1/e) para función monótona submodular bajo restricción de cardinalidad. |
| G2-V1 con costos | Heurísticas de cobertura presupuestada y referencia exacta limitada | No se debe transferir automáticamente la garantía de cardinalidad a costos arbitrarios. |
| G2-V2 | Optimización conjunta por rondas y fallas fijadas | La búsqueda exacta es una referencia limitada por estados/transiciones; la heurística secuencial es comparativa. |
| G2-V3 aditivo/competencia | Objetivos distintos definidos por el equipo | Las ecuaciones son supuestos explícitos del equipo cuando la especificación externa no determina las fórmulas. |
| Influencia vecinal logarítmica | Beneficio propio más aportes ponderados de vecinos | La garantía debe enunciarse únicamente bajo las hipótesis documentadas del modelo logarítmico. |
| Modelos tabulados y multirronda vecinal | Contratos experimentales separados | No son sustitutos de V2 ni fórmulas oficiales confirmadas del curso. |

Antes de afirmar una garantía, identificar: función objetivo, dominio, restricciones, monotonía, submodularidad/DR-submodularidad y si los costos cambian el conjunto factible.

## 5. Complejidad y medición

Al explicar complejidad, separar:
- (N): número de nodos.
- (B): presupuesto entero.
- (T): rondas.
- (k): cupo de participantes.
- (|E|): número de aristas.
- (S): estados o asignaciones exploradas por un algoritmo exacto.

Una referencia exacta puede ser útil como juez para casos pequeños, pero su costo crece combinatoriamente. Los umbrales configurables no indican una limitación del modelo; evitan que una búsqueda exacta excesiva consuma recursos sin control.

Los benchmarks generan instancias sintéticas reproducibles. Sus tiempos dependen del equipo y no deben presentarse como tiempos medidos sobre una red real o sobre un JSON oficial que no se haya ejecutado.

## 6. Evidencia que conviene mostrar

Cada expediente bajo `resultados/ejecuciones/` conserva, según el tipo de caso:
- `entrada.json`: contenido de entrada usado.
- `informe.json`: informe completo.
- `resultado.json` y `resultado.csv`: solución y resumen.
- `trazas.json` y `trazas.csv`: decisiones intermedias.
- `verificacion.json` y `verificacion.csv`: comprobaciones independientes.
- `metadatos.json`: duración, entorno, algoritmo y configuración aplicada.

El resumen consolidado se registra en `resultados/resumen.csv`.

## 7. Preparación antes de la sustentación

```bash
git switch main
git pull origin main
python -m pip install -r requirements.txt
python -m unittest discover -s pruebas -v
```

Para la interfaz, instalar también Streamlit (si no está incluido en el entorno) y ejecutar `streamlit run interfaz/aplicacion.py`.

Ensayar con un archivo JSON sintético que respete uno de los contratos existentes, cambiando semillas, identificadores y dimensiones dentro de las restricciones del modelo. La prueba debe confirmar que el ejecutor no depende de nombres de nodos ni tamaños fijos del ejemplo.

## 8. Preguntas de práctica

1. ¿Cómo reconoce el ejecutor qué variante debe utilizar?
2. ¿Por qué se conserva el JSON original en el expediente?
3. ¿Qué diferencia hay entre factibilidad y optimalidad?
4. ¿Por qué se limita la búsqueda exacta?
5. ¿Qué condiciones requiere la garantía (1-1/e)?
6. ¿Por qué no se puede extender esa garantía automáticamente a costos arbitrarios?
7. ¿Qué significa que las ecuaciones de V3 sean supuestos del equipo?
8. ¿Qué información aporta la verificación independiente?
9. ¿Qué diferencia existe entre un benchmark sintético y una instancia docente?
10. ¿Cómo ejecutarías un JSON nuevo sin modificar el código fuente?


## 9. Demostración de ejecución por lotes

El proyecto permite ejecutar varias instancias JSON sin detener el lote por un archivo inválido:

```bash
python -m algoritmos.lote_casos datos/suministrados --output-dir resultados/lote_sustentacion
```

El proceso genera `resumen_lote.csv` e `informe_lote.json`. La carpeta `datos/suministrados/` contiene instancias de entrada preparadas; `datos/sinteticos/` contiene ejemplos y datos generados por los experimentos.

Preguntas que pueden surgir:

1. **¿Qué ocurre si un JSON está mal formado?** Se registra el error de ese archivo y se continúa con los siguientes.
2. **¿Qué significa una verificación válida?** Que las restricciones comprobadas por el verificador se cumplen; no significa automáticamente que la solución sea óptima.
3. **¿Las llamadas Python son operaciones del algoritmo?** No. Son llamadas observadas por el perfilador y sirven como proxy de ejecución.
4. **¿La memoria pico es toda la memoria del programa?** No necesariamente; `tracemalloc` registra asignaciones rastreadas por Python.
5. **¿Por qué separar los datos suministrados y sintéticos?** Para distinguir las instancias de entrada preparadas de las generadas por las campañas experimentales.
