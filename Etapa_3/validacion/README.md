# Parte 2. Validación del agente

Desde la raíz del repositorio, con el entorno de la [Etapa 3](../README.md) activo y `qwen3:8b` disponible en Ollama, reproduce las dos corridas:

```powershell
python Etapa_3/validacion/validar.py --solo-resnet --salida Etapa_3/resultados/repeticion_resnet
python Etapa_3/validacion/validar.py --muestra-agente --lote 4 --salida Etapa_3/resultados/repeticion_agente
```

Usa un directorio de salida nuevo para cada corrida. La semilla de selección es 2026. El agente recibe la misma pregunta en todas las sesiones y solo conoce las posiciones. La evaluación usa las etiquetas después de la inferencia. Se conservan los pesos y los umbrales de la Parte 1.

La ResNet se evaluó sobre las 134 entradas de la tabla. La corrida del agente toma 38 de ellas para acotar el tiempo de inferencia local, con hasta cuatro entradas de una variante por sesión. Incluye los primeros ocho casos limpios, una muestra por clase de cada par y los primeros dos casos de cada variante restante, o todos si la variante tiene menos de dos. La regla de selección usa el orden de generación y las etiquetas de los pares. Para comparar el agente y ResNet sobre el mismo conjunto, usa el informe de la submuestra, que contiene las dos filas por variante. Si se omite `--muestra-agente`, el agente recorre el conjunto completo.

| Escenario | Entradas | Selección |
|---|---:|---|
| Dominio | 24 | Una imagen original de test por cada clase sorteada, excluyendo las seis clases del grupo de pares |
| Ambiguos, pares visualmente parecidos | 24 | Cuatro imágenes originales por clase de cada par: ku/pu, e/kipisi y monsi/sinpin |
| Ambiguos, trazos incompletos | 8 | Primeros ocho originales limpios con el 50 % derecho de la caja de tinta eliminado |
| Fuera de dominio | 28 | Ocho letras, ocho cifras, ocho símbolos o combinaciones y cuatro dibujos simples |
| Mala calidad | 48 | Las mismas ocho muestras limpias, con una variante por cada deterioro |
| Controles | 2 | Imagen blanca y mancha negra uniforme |
| Papel | Variable | Fotos aportadas, cada una con un glifo aislado y su palabra anotada |

Los pares se eligieron a partir de las confusiones de la ResNet de la Etapa 2. Se incluyeron ku/pu y e/kipisi por su frecuencia, y monsi/sinpin por su confusión en ambos sentidos. Dentro de esos pares se muestrea por clase, sin seleccionar por el resultado individual de la ResNet. Las muestras incompletas y deterioradas conservan la etiqueta del original como objetivo de reconocimiento. La variante incompleta y el recorte moderado comparten un tipo de deterioro, con severidades diferentes.

Las variantes se generan en un lienzo de 128 × 128 con la tinta centrada y un lado máximo de 96 píxeles. Se usa ruido gaussiano de desviación 40 en escala de grises, desenfoque gaussiano de radio 4, rotación de 35°, recorte del 22 % derecho de la caja de tinta, engrosamiento con vecindad 9 × 9 y adelgazamiento con vecindad 5 × 5. Los ocho originales permiten comparar qué cambia al aplicar cada deterioro. Las perturbaciones que comparten imagen base son observaciones relacionadas.

Para evaluar escritura en papel, toma fotos con un glifo aislado por imagen y anota la palabra que la persona intentó escribir. Crea un CSV UTF-8 con columnas `archivo,palabra`, con rutas relativas al directorio del CSV. Usa nombres de archivo sin datos personales. Para repetir el caso original de A7, añade la ruta a esa imagen:

```powershell
python Etapa_3/validacion/validar.py --muestra-agente --lote 4 --salida Etapa_3/resultados/validacion_con_fotos --fotos fotos.csv --a7 A7.png
```

El experimento incluye un A7 tipográfico. El original, si se suministra, cuenta en una variante aparte. El diseño fuera de dominio es una prueba de estrés acotada y no estima una tasa de rechazo para todos los símbolos posibles.

## Evidencia y métricas

- `config.json` registra las versiones, la semilla, los parámetros y la huella de los pesos, la calibración y la partición.
- `glifos.csv` incluye estado y palabra de ambos sistemas, confianza, etiqueta y referencia al registro y posición. Los archivos de las imágenes se identifican por nombre y SHA-256. Las imágenes generadas solo se usan en un directorio temporal.
- `sesiones.csv` y `registros/*.jsonl` permiten rastrear las llamadas de herramienta, cada intento de entrega, los errores del verificador y la respuesta final.
- `metricas.csv` e `informe.md` resumen los conteos y casos concretos. Si terminó una sesión sin respuesta verificada, sus glifos quedan como `sin_entrega` y cuentan en el denominador de cobertura.
- `--solo-resnet` permite correr el diagnóstico de la herramienta sin un servidor Ollama. Las intervenciones y la fidelidad requieren ejecutar el agente.

La exactitud se calcula sobre glifos aceptados y etiquetados. Se reporta el riesgo entre aceptadas, contando cada aceptación fuera de dominio como error, y la cobertura estricta sobre todas las entradas. Los conteos de dudosas muestran cuántas entradas recibieron una hipótesis con advertencia. La tasa de rechazo fuera de dominio se calcula sobre todas las entradas de ese escenario. Para medir fidelidad, comparamos cada salida estructurada final con el estado y palabra de ResNet y registramos cuántas posiciones fueron clasificadas por la herramienta. Esto importa porque una respuesta puede respetar las reglas del verificador incluso si es más cauta que la herramienta.

Una predicción errónea que ResNet acepta con alta confianza puede superar el verificador si el LLM la repite. El verificador conoce la relación entre la herramienta y la entrega. Carece de la etiqueta verdadera y de acceso a la imagen. El conjunto es pequeño y un riesgo de cero en una variante solo describe los casos evaluados.

## Corridas de la entrega

- [Análisis de resultados y limitaciones](../resultados/analisis_validacion.md).
- [Diagnóstico completo de ResNet](../resultados/validacion_resnet/informe.md).
- [Submuestra con el agente](../resultados/validacion_agente/informe.md).
- [Sesión piloto con ocho glifos](../resultados/validacion_piloto/README.md).
