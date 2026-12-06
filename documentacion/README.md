# Índice de documentación

Este directorio reúne la documentación matemática, técnica y experimental de ProyectoRed_ADAG2.

## Recorrido recomendado

1. [README principal](../README.md): propósito, instalación y comandos habituales.
2. [Manual técnico](manual_tecnico.md): arquitectura, contratos, módulos, CLI, ejecución masiva, interfaz y pruebas.
3. [Análisis teórico](analisis_teorico.md): objetivos, propiedades, garantías y complejidad.
4. [Diagramas](diagramas.md): arquitectura lógica, flujo de ejecución y evidencias.
5. [Análisis experimental](analisis_experimental.md): diseño de campañas, métricas y límites de interpretación.
6. [Datos suministrados](../datos/suministrados/README.md): catálogo de instancias y comandos.
7. [Guía de estudio](../sustentacion/guia_estudio.md): preparación conceptual.
8. [Guía de ejecución en vivo](../sustentacion/guia_cambios_en_vivo.md): ejecución de instancias nuevas durante la sustentación.

## Documentos por modelo

| Documento | Contenido |
|---|---|
| [Influencia vecinal](modelo_influencia_vecinal.md) | Formulación logarítmica ponderada, algoritmos y relajación continua. |
| [Interacciones en grafo](modelo_interacciones_grafo.md) | Escenarios aditivo y competencia, hipótesis y consecuencias. |
| [Análisis teórico](analisis_teorico.md) | Asignación discreta, Maximum Coverage y variantes G2. |

## Criterios de lectura

- Distinguir los contratos principales de las extensiones experimentales.
- Separar supuestos de modelado del equipo y especificaciones externas.
- No confundir factibilidad, optimalidad exacta y calidad empírica.
- Reportar semillas, repeticiones, tamaño de instancia y entorno junto con los benchmarks.
- Mantener sincronizados los comandos y las rutas con la estructura real del repositorio.

## Organización de datos

- `datos/suministrados/`: instancias de entrada preparadas para ejecución.
- `datos/sinteticos/`: instancias generadas por los experimentos.
- `resultados/`: informes, métricas y evidencias producidas por las ejecuciones.
