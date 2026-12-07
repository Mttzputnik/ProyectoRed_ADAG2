# Índice de documentación

Este directorio reúne la documentación matemática, técnica y experimental de ProyectoRed_ADAG2. Los antiguos documentos de requisitos G2 y de modelo de interacciones se consolidaron en el informe de entrega y en el análisis teórico para evitar duplicidad sin perder sus especificaciones.

## Recorrido recomendado

1. [README principal](../README.md): propósito, instalación y comandos habituales.
2. [Informe consolidado G2](informe_segunda_entrega_g2.md): variantes, teoría, controles y resultados medidos.
3. [Manual técnico](manual_tecnico.md): arquitectura, contratos, módulos, CLI, ejecución masiva, interfaz y pruebas.
4. [Análisis teórico](analisis_teorico.md): objetivos, propiedades, garantías, complejidad y formulación detallada de G2-V3.
5. [Diagramas](diagramas.md): arquitectura lógica, flujo de ejecución y evidencias.
6. [Análisis experimental](analisis_experimental.md): diseño de campañas, métricas y límites de interpretación.
7. [Datos suministrados](../datos/suministrados/README.md): catálogo de instancias y comandos.
8. [Guía de estudio](../sustentacion/guia_estudio.md): preparación conceptual.
9. [Guía de ejecución en vivo](../sustentacion/guia_cambios_en_vivo.md): ejecución de instancias nuevas durante la sustentación.

## Documentos por modelo

| Documento | Contenido |
|---|---|
| [Informe consolidado G2](informe_segunda_entrega_g2.md) | Informe único para la segunda entrega, matriz de cumplimiento, resultados y reproducibilidad. |
| [Influencia vecinal](modelo_influencia_vecinal.md) | Formulación logarítmica ponderada, algoritmos y relajación continua. |
| [Análisis teórico](analisis_teorico.md) | Asignación discreta, Maximum Coverage, variantes G2 y supuestos explícitos del modelo de interacción en grafo. |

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
