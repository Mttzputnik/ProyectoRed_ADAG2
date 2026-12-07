# Guía de cambios en vivo — ProyectoRed_ADAG2

Guía operativa para recibir un JSON durante una sustentación, ejecutarlo, explicar el resultado y realizar cambios pequeños de configuración sin alterar los contratos.

## 1. Antes de comenzar

```bash
git switch main
git pull origin main
python -m pip install -r requirements.txt
python -m unittest discover -s pruebas -v
```

Para usar Streamlit, instalarlo en el entorno y abrir:

```bash
streamlit run interfaz/aplicacion.py
```

## 2. Ejecutar un JSON recibido

Guardar el archivo en una carpeta de trabajo, por ejemplo `casos_vivo/`, y ejecutar:

```bash
python -m algoritmos.ejecutor_casos casos_vivo/caso_profesora.json
```

El control oficial de competencia V3 también se puede demostrar directamente desde su fixture:

```bash
python -m algoritmos.ejecutor_casos datos/suministrados/control_competencia_dos_nodos.json
```

También se puede indicar una salida explícita:

```bash
python -m algoritmos.ejecutor_casos casos_vivo/caso_profesora.json --output resultados/caso_profesora.json
```

Para revisar todas las opciones:

```bash
python -m algoritmos.ejecutor_casos --help
```

## 3. Ejecutar las reglas individuales asignadas

La variante 2 corresponde a rondas con fallas y la variante 3 al grafo de competencia. Cada una admite las tres reglas:

```bash
# V2 — ejecutar una de las reglas 1, 2 o 3
python -m algoritmos.reglas_sustentacion datos/suministrados/rondas_con_fallas.json --variant 2 --rule 1 --failure-probability 0.2 --seed 2026

# V3 — control oficial de dos nodos
python -m algoritmos.reglas_sustentacion datos/suministrados/control_competencia_dos_nodos.json --variant 3 --rule 1
```

Cambiar `--rule` por `2` o `3` para ejecutar las otras reglas. En Streamlit, abrir **Sustentación individual — reglas G2**, seleccionar la variante disponible según el JSON cargado, seleccionar la regla y ejecutar. Conservar la salida JSON completa: incluye alternativa elegida y traza.

La regla 1 de V3 transfiere una sola unidad entre vecinos y solo acepta mejoras estrictas. Por ello no debe confundirse con la heurística de transferencia de bloques que resuelve el control grupal de competencia con utilidad 9.

## 3. Qué revisar en el resultado

- `caso`: contrato identificado.
- `verificacion.valido`: resultado de la verificación independiente.
- `resultado`: selección, asignación, objetivo y trazas que correspondan.
- `heuristica_secuencial`: comparación adicional de V2, cuando aplica.
- `evidencias`: ubicación del expediente generado.

No afirmar optimalidad solo porque `verificacion.valido` sea verdadero. Revisar si el campo de solución exacta existe y si el algoritmo completó su búsqueda.

## 4. Ajustar límites de búsqueda

Los límites evitan ejecutar referencias exactas demasiado grandes. Ejemplos:

```bash
# V1: máximo de nodos para referencia exacta
python -m algoritmos.ejecutor_casos casos_vivo/v1.json --exact-max-nodes 20

# V2: límites de búsqueda
python -m algoritmos.ejecutor_casos casos_vivo/v2.json --max-states 1500000 --max-transitions 12000000

# V3: referencia exacta por estados
python -m algoritmos.ejecutor_casos casos_vivo/v3.json --exact-max-states 300000
```

Aumentar límites no garantiza que una búsqueda termine rápido. En instancias grandes, conservar la heurística y reportar que la referencia exacta no está disponible puede ser la decisión correcta.

## 5. Usar configuración externa

El ejecutor admite `--model-config`. El archivo debe contener únicamente claves reconocidas por `algoritmos/configuracion_modelo.py`. Ejemplo:

```json
{
  "v1": {
    "exact_max_nodes": 16
  },
  "v2": {
    "max_states": 1000000,
    "max_transitions": 10000000
  },
  "v3": {
    "gamma": 0.5,
    "influence": {
      "alpha": 0.3,
      "max_allocations": 200000
    }
  }
}
```

Ejecutar:

```bash
python -m algoritmos.ejecutor_casos casos_vivo/caso.json --model-config casos_vivo/config.json
```

Las claves desconocidas y límites inválidos deben rechazarse; no editar el JSON de entrada de la profesora para cambiar configuración global.

## 6. Evidencia y reproducibilidad

Cada ejecución crea un expediente con entrada, salida, trazas, verificaciones y metadatos. Para cambiar su directorio:

```bash
python -m algoritmos.ejecutor_casos casos_vivo/caso.json --evidence-dir resultados/sustentacion
```

Para no crear evidencia automática:

```bash
python -m algoritmos.ejecutor_casos casos_vivo/caso.json --no-evidence
```

El resumen de ejecuciones se conserva en `resultados/resumen.csv`.

Para preparar los cinco expedientes reproducibles de V1, políticas de V2 y control V3:

```bash
python -m experimentos.generar_evidencias_controles
```

## 7. Después de cambiar código

```bash
python -m compileall -q algoritmos pruebas interfaz experimentos
python -m unittest discover -s pruebas -v
```

Si se modifica una función objetivo o una restricción, actualizar también su verificador independiente y sus pruebas. No debilitar las pruebas para hacerlas pasar.


## Ejecutar varios JSON recibidos

Si se reciben varias instancias, guardarlas en una carpeta y ejecutar:

```bash
python -m algoritmos.lote_casos casos_vivo --output-dir resultados/lote_sustentacion
```

Revisar `resumen_lote.csv` para identificar archivos correctos, errores de contrato y verificaciones fallidas. Un lote exitoso no implica que todas las soluciones sean óptimas; comprobar si cada referencia exacta terminó.
