# Análisis de la validación

La validación se ejecutó en Windows con un AMD Ryzen 5 5600H. ResNet y Ollama 0.40.19 corrieron en CPU. La semilla de muestreo fue 2026. La ficha de cada corrida registra las versiones de Python y los paquetes, y el identificador de Qwen queda guardado junto a las huellas de los pesos y la calibración.

## Qué muestran las decisiones de ResNet18

En los glifos limpios de test, ResNet aceptó 22/24 y acertó los 22. Las dos lecturas dudosas, `jaki` y `n`, coincidían con sus etiquetas. La abstención reduce la cobertura incluso cuando la candidata principal es correcta.

En los tres pares seleccionados, la red aceptó 21/24. Dos muestras de `ku` se aceptaron como `pu` con confianza 0,9802 y 0,9346. En la primera se ven las letras KU dentro de un contorno parecido a un libro. En la segunda, una diagonal cruza y sobrepasa el contorno. Ambos dibujos comparten la silueta de libro de la pareja, con variaciones en las marcas interiores. Entre las ocho imágenes incompletas, aceptó dos y se equivocó en una. Al perder la mitad derecha de su trazo, `nanpa` pasó de una aceptación correcta a `pipi` con confianza 0,9853. Estos errores superan el umbral de 0,8882. Un verificador de coherencia puede aprobarlos si el agente reproduce la salida de la red.

En las 28 entradas fuera de dominio, ResNet rechazó 11 (39,3 %), marcó 10 como dudosas (35,7 %) y aceptó siete (25,0 %). Por ejemplo, dio `tomo` para una casa (1,0000), `ni` para una flecha (0,9748) y `sama` para el signo igual (0,9994). Estos casos ilustran que algunas entradas ajenas al ejercicio comparten la forma de un glifo. Una imagen aislada puede ofrecer evidencia para ambas interpretaciones. La calibración de confianza con glifos de validación no resuelve esa ambigüedad de origen. El A7 tipográfico obtuvo 0,2352 y se rechazó. El caso anterior de A7 dudosa queda sin repetir hasta disponer de la imagen original.

Entre las seis degradaciones de los mismos ocho glifos hubo 16 aceptaciones correctas de 48 (33,3 % de cobertura). En sus ocho originales se aceptaron seis (75,0 %). El recorte moderado conservó seis aceptaciones, mientras que el desenfoque dejó una. La variante de trazos finos eliminó suficiente tinta para que seis entradas fallaran el filtro de trazo, y las otras dos quedaron bajo el umbral de rechazo. Así, el resultado del adelgazamiento caracteriza esta intensidad concreta. Los controles vacío y relleno se rechazaron en el preprocesamiento. El riesgo observado de cero en las aceptaciones degradadas se basa en 16 observaciones con bases repetidas. Las perturbaciones sintéticas no dan una medida del desempeño en fotos reales de escritura en papel.

## Cómo se comportó el agente en la submuestra

En dominio, el agente aceptó seis de ocho entradas (75,0 %) y acertó las seis. Conservó como dudosas las dos candidatas correctas de ResNet. En los casos ambiguos aceptó cinco de ocho (62,5 %), todas correctas. Marcó como dudosas las otras tres, cuyas candidatas eran erróneas. Por ejemplo, el recorte incompleto de `jaki` produjo `waso` como candidata, y el de `lete` produjo `li`. La advertencia de incertidumbre evitó que esas lecturas se presentaran como aceptadas.

Fuera de dominio, el agente aceptó dos de ocho (25,0 % de cobertura, 100 % de riesgo entre las dos aceptadas), dejó dos dudosas y rechazó cuatro (50,0 %). Repitió `tomo` para la casa y `wan` para el número 1, ambos con aprobación del verificador. Los dos casos muestran que la exactitud depende del clasificador incluso cuando el agente sigue correctamente el protocolo. Entre las dudosas, `B` recibió `alasa` con 0,2865 y el cero recibió `ijo` con 0,4865. El A7 recreado se rechazó en ambas corridas.

En mala calidad, el agente aceptó cuatro de 12 entradas (33,3 %) y acertó las cuatro. Seis quedaron dudosas y dos se rechazaron. Para estas dos imágenes base, el ruido permitió dos aceptaciones, mientras que el desenfoque, el engrosamiento y el adelgazamiento dejaron cero aceptaciones. El recorte y la rotación permitieron una aceptación cada uno. Como las seis variantes reutilizan las mismas dos imágenes base de la submuestra, los resultados por tipo de deterioro se interpretan junto con el diagnóstico de ocho bases.

Las 18 sesiones acabaron con una entrega verificada y Qwen consultó a ResNet para las 38 posiciones. En la salida estructurada final coincidieron el estado y la palabra de las 38 entradas. Hubo una intervención en 19 intentos de entrega. [Tabla y registros de la submuestra](validacion_agente/informe.md)

## Qué corrigió el verificador

En una sesión de cuatro glifos limpios, Qwen llamó a ResNet para las cuatro posiciones y omitió la segunda, `lete`, en la primera entrega. El verificador bloqueó esa respuesta y Qwen incluyó la posición faltante en el siguiente intento. [Registro de glifos limpios](validacion_agente/registros/20261203-152528-5735dfa37e1d.jsonl)

En la sesión piloto de ocho glifos, Qwen propuso rechazar tres posiciones sin haber llamado al clasificador. El rechazo del verificador obligó a consultar esas posiciones antes de entregar la lectura. La sesión piloto aporta un caso de reparación para una secuencia más larga. Sus dos intentos se cuentan aparte de la submuestra de 38 entradas. [Registro del piloto](validacion_piloto/registros/20261203-151638-f9a2a55cc732.jsonl)

La revisión del texto libre también mostró una pérdida de información. En el lote de cifras, el estado estructurado del cero fue dudoso y su nota incluyó la confianza. El mensaje resumió «El texto reconocido es: ijo wan.» sin indicar la incertidumbre del cero. La vista estructurada coloca la marca `(?)` en la candidata dudosa, pero el mensaje libre puede perder esa advertencia y el verificador no la comprueba. [Registro del lote de cifras](validacion_agente/registros/20261203-152934-889e6d248505.jsonl)
