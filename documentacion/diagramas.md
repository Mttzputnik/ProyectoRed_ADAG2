# Diagramas del proyecto

Los diagramas describen la arquitectura y el flujo implementados en el repositorio. Las fórmulas de G2-V3 se identifican como supuestos del equipo, no como especificación oficial.

## 1. Arquitectura lógica por capas

La arquitectura se representa primero como una vista de alto nivel para distinguir presentación, orquestación, núcleo algorítmico, verificación y evidencias.

![Arquitectura por capas de Proyecto Red ADAG2](../assets/arquitectura-proyecto.svg)

El flujo lógico detallado se conserva en Mermaid para facilitar su mantenimiento desde el repositorio:

```mermaid
flowchart TB
    subgraph Entrada
      JSON[Casos JSON suministrados o cargados]
      CLI[CLI: ejecutor_casos]
      WEB[Streamlit: aplicacion]
    end
    subgraph Nucleo["Núcleo de dominio"]
      DISPATCH[Despachador de variantes]
      V1[G2-V1: costos]
      V2[G2-V2: rondas y fallas]
      V3[G2-V3: interacciones]
      VERIFY[Verificación independiente]
      EVID[Servicio de evidencias]
    end
    subgraph Salida
      REPORT[Informe JSON]
      TRACE[Trazas CSV y JSON]
      CHECK[Verificaciones CSV y JSON]
      UI[Vistas y gráficas]
    end
    JSON --> CLI
    JSON --> WEB
    CLI --> DISPATCH
    WEB --> DISPATCH
    DISPATCH --> V1
    DISPATCH --> V2
    DISPATCH --> V3
    V1 --> VERIFY
    V2 --> VERIFY
    V3 --> VERIFY
    VERIFY --> REPORT
    REPORT --> EVID
    EVID --> TRACE
    EVID --> CHECK
    EVID --> REPORT
    REPORT --> UI
```

## 2. Flujo de ejecución y auditoría

```mermaid
flowchart TD
    A[Leer archivo JSON] --> B{Validar contrato}
    B -- No válido --> X[Informar error]
    B -- Válido --> C[Identificar variante]
    C --> D[Ejecutar algoritmo principal]
    D --> E{¿Existe comparación heurística?}
    E -- Sí --> F[Ejecutar heurística de referencia]
    E -- No --> G[Verificar solución]
    F --> G
    G --> H[Recalcular restricciones y objetivo]
    H --> I[Construir informe]
    I --> J[Crear carpeta única de ejecución]
    J --> K[Guardar informe y resultado JSON]
    J --> L[Exportar trazas CSV/JSON]
    J --> M[Exportar verificaciones CSV/JSON]
    K --> N[Mostrar resumen y ruta]
    L --> N
    M --> N
```

## 3. Modelos y estrategias comparadas

```mermaid
flowchart LR
    G2[Problema G2] --> V1[V1 · Costos]
    G2 --> V2[V2 · Rondas y fallas]
    G2 --> V3[V3 · Interacción en grafo]
    V1 --> A1[Voraz por razón]
    V1 --> A2[Algoritmos A y B]
    V1 --> A3[Referencia exacta]
    V2 --> B1[Heurística secuencial]
    V2 --> B2[Optimización exacta conjunta]
    V3 --> C1[Voraz marginal]
    V3 --> C2[Referencia exacta]
```

### Interpretación de los modelos

- **V1:** cobertura de elementos con costo de participación y presupuesto global.
- **V2:** calendario de asignación por rondas, fallas fijadas, cupo de participantes y presupuesto compartido. Se compara la heurística secuencial con la búsqueda exacta conjunta.
- **V3 aditivo:** el equipo propone una utilidad separable con influencia ponderada por el grado del nodo. Bajo las hipótesis documentadas de concavidad, el voraz marginal es óptimo para ese modelo.
- **V3 competencia:** el equipo propone descontar el solapamiento de utilidad entre extremos de cada arista. El voraz se compara con enumeración exacta; no se atribuye una garantía de aproximación.

## 4. Evidencias generadas

Cada ejecución del CLI o de Streamlit crea una carpeta independiente en `resultados/ejecuciones/`. Incluye:

| Archivo | Contenido |
|---|---|
| `informe.json` | Informe completo de la ejecución. |
| `resultado.json` y `resultado.csv` | Resultado y campos tabulares. |
| `trazas.json` y `trazas.csv` | Pasos registrados por los algoritmos. |
| `verificacion.json` y `verificacion.csv` | Estado y comprobaciones independientes. |
| `metadatos.json` | Caso, archivo de entrada y fecha UTC. |

Las carpetas de ejecución se generan con identificadores únicos para evitar sobrescribir evidencia previa. Los CSV usan UTF-8 con BOM para facilitar su apertura en hojas de cálculo.


## 5. Configuración centralizada

```mermaid
flowchart TD
    JSONCFG[Archivo opcional de configuración] --> VALID[Validar claves y tipos]
    DEFAULT[Configuración predeterminada] --> MERGE[Combinar configuración]
    VALID --> MERGE
    MERGE --> LIMITS[Límites efectivos V1, V2 y V3]
    MERGE --> MODEL[Hipótesis y ecuaciones documentadas]
    LIMITS --> RUN[Ejecutor]
    MODEL --> EVID[Metadatos de evidencia]
    RUN --> EVID
```

## 6. Navegación del panel

```mermaid
flowchart TD
    APP[Aplicación Streamlit] --> NAV{Navegación}
    NAV --> EXEC[Ejecutar caso]
    NAV --> HIST[Historial y experimentos]
    EXEC --> LOAD[Cargar JSON]
    LOAD --> SOLVE[Resolver y verificar]
    SOLVE --> SAVE[Guardar expediente y resumen]
    HIST --> FILTER[Filtrar por variante]
    FILTER --> INSPECT[Inspeccionar entrada e informe]
    HIST --> BENCH[Seleccionar CSV de benchmark]
    BENCH --> COMP[Comparar tiempos y utilidad]
```

## 7. Modelo de datos del expediente

```mermaid
classDiagram
    class Ejecucion {
      +string id_ejecucion
      +datetime fecha_utc
      +string caso
      +string algoritmo
      +float duracion_segundos
      +string python_version
    }
    class Entrada {
      +JSON original
    }
    class Parametros {
      +JSON parametros_ejecucion
      +JSON configuracion_modelo
    }
    class Informe {
      +JSON resultado
      +JSON verificacion
      +JSON trazas
    }
    Ejecucion *-- Entrada
    Ejecucion *-- Parametros
    Ejecucion *-- Informe
```


## Ejecución masiva

```mermaid
flowchart TD
    A[Carpeta JSON] --> B[Descubrimiento recursivo ordenado]
    B --> C[Procesar archivo]
    C --> D{JSON y contrato válidos?}
    D -->|No| E[Registrar error y continuar]
    D -->|Sí| F[Resolver y verificar]
    F --> G[Medir y guardar evidencia]
    E --> H[Resumen CSV e informe JSON]
    G --> H
```

Las entradas suministradas se ubican en `datos/suministrados/`; las instancias sintéticas generadas se conservan en `datos/sinteticos/`.
