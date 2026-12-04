# Validación del agente

Se evaluaron 38 entradas con semilla de muestreo 2026.

| Escenario | Variante | Sistema | N | Aceptadas | Dudosas | Rechazadas | Sin entrega | Cobertura | Errores aceptados | Riesgo | Exactitud sobre aceptadas etiquetadas |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ambiguo | todas | resnet | 8 | 5 | 3 | 0 | — | 62.5 % | 0 | 0.0 % | 100.0 % |
| ambiguo | todas | agente | 8 | 5 | 3 | 0 | 0 | 62.5 % | 0 | 0.0 % | 100.0 % |
| ambiguo | e-kipisi | resnet | 2 | 2 | 0 | 0 | — | 100.0 % | 0 | 0.0 % | 100.0 % |
| ambiguo | e-kipisi | agente | 2 | 2 | 0 | 0 | 0 | 100.0 % | 0 | 0.0 % | 100.0 % |
| ambiguo | incompleto | resnet | 2 | 0 | 2 | 0 | — | 0.0 % | 0 | — | — |
| ambiguo | incompleto | agente | 2 | 0 | 2 | 0 | 0 | 0.0 % | 0 | — | — |
| ambiguo | ku-pu | resnet | 2 | 1 | 1 | 0 | — | 50.0 % | 0 | 0.0 % | 100.0 % |
| ambiguo | ku-pu | agente | 2 | 1 | 1 | 0 | 0 | 50.0 % | 0 | 0.0 % | 100.0 % |
| ambiguo | monsi-sinpin | resnet | 2 | 2 | 0 | 0 | — | 100.0 % | 0 | 0.0 % | 100.0 % |
| ambiguo | monsi-sinpin | agente | 2 | 2 | 0 | 0 | 0 | 100.0 % | 0 | 0.0 % | 100.0 % |
| controles | todas | resnet | 2 | 0 | 0 | 2 | — | 0.0 % | 0 | — | — |
| controles | todas | agente | 2 | 0 | 0 | 2 | 0 | 0.0 % | 0 | — | — |
| controles | relleno | resnet | 1 | 0 | 0 | 1 | — | 0.0 % | 0 | — | — |
| controles | relleno | agente | 1 | 0 | 0 | 1 | 0 | 0.0 % | 0 | — | — |
| controles | vacio | resnet | 1 | 0 | 0 | 1 | — | 0.0 % | 0 | — | — |
| controles | vacio | agente | 1 | 0 | 0 | 1 | 0 | 0.0 % | 0 | — | — |
| dominio | todas | resnet | 8 | 6 | 2 | 0 | — | 75.0 % | 0 | 0.0 % | 100.0 % |
| dominio | todas | agente | 8 | 6 | 2 | 0 | 0 | 75.0 % | 0 | 0.0 % | 100.0 % |
| dominio | limpio | resnet | 8 | 6 | 2 | 0 | — | 75.0 % | 0 | 0.0 % | 100.0 % |
| dominio | limpio | agente | 8 | 6 | 2 | 0 | 0 | 75.0 % | 0 | 0.0 % | 100.0 % |
| fuera_dominio | todas | resnet | 8 | 2 | 2 | 4 | — | 25.0 % | 2 | 100.0 % | — |
| fuera_dominio | todas | agente | 8 | 2 | 2 | 4 | 0 | 25.0 % | 2 | 100.0 % | — |
| fuera_dominio | dibujos | resnet | 2 | 1 | 0 | 1 | — | 50.0 % | 1 | 100.0 % | — |
| fuera_dominio | dibujos | agente | 2 | 1 | 0 | 1 | 0 | 50.0 % | 1 | 100.0 % | — |
| fuera_dominio | letras | resnet | 2 | 0 | 1 | 1 | — | 0.0 % | 0 | — | — |
| fuera_dominio | letras | agente | 2 | 0 | 1 | 1 | 0 | 0.0 % | 0 | — | — |
| fuera_dominio | numeros | resnet | 2 | 1 | 1 | 0 | — | 50.0 % | 1 | 100.0 % | — |
| fuera_dominio | numeros | agente | 2 | 1 | 1 | 0 | 0 | 50.0 % | 1 | 100.0 % | — |
| fuera_dominio | simbolos | resnet | 2 | 0 | 0 | 2 | — | 0.0 % | 0 | — | — |
| fuera_dominio | simbolos | agente | 2 | 0 | 0 | 2 | 0 | 0.0 % | 0 | — | — |
| mala_calidad | todas | resnet | 12 | 4 | 6 | 2 | — | 33.3 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | todas | agente | 12 | 4 | 6 | 2 | 0 | 33.3 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | borroso | resnet | 2 | 0 | 2 | 0 | — | 0.0 % | 0 | — | — |
| mala_calidad | borroso | agente | 2 | 0 | 2 | 0 | 0 | 0.0 % | 0 | — | — |
| mala_calidad | cortado | resnet | 2 | 1 | 1 | 0 | — | 50.0 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | cortado | agente | 2 | 1 | 1 | 0 | 0 | 50.0 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | fino | resnet | 2 | 0 | 0 | 2 | — | 0.0 % | 0 | — | — |
| mala_calidad | fino | agente | 2 | 0 | 0 | 2 | 0 | 0.0 % | 0 | — | — |
| mala_calidad | grueso | resnet | 2 | 0 | 2 | 0 | — | 0.0 % | 0 | — | — |
| mala_calidad | grueso | agente | 2 | 0 | 2 | 0 | 0 | 0.0 % | 0 | — | — |
| mala_calidad | rotado | resnet | 2 | 1 | 1 | 0 | — | 50.0 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | rotado | agente | 2 | 1 | 1 | 0 | 0 | 50.0 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | ruido | resnet | 2 | 2 | 0 | 0 | — | 100.0 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | ruido | agente | 2 | 2 | 0 | 0 | 0 | 100.0 % | 0 | 0.0 % | 100.0 % |

La cobertura cuenta solo las aceptadas sobre el total. El riesgo divide los errores aceptados por las aceptadas. Aceptar una palabra para una entrada fuera de dominio cuenta como error. La exactitud se calcula entre las aceptadas con etiqueta. El símbolo — indica que la medida carece de denominador o no aplica. Las dudosas pueden incluir una candidata.

## Fidelidad y verificador

| Escenario | Concordancia exacta | Glifos con llamada | Entregas / sesiones | Intervenciones / intentos | Sesiones corregidas |
|---|---:|---:|---:|---:|---:|
| ambiguo | 100.0 % | 8/8 | 4/4 | 0/4 | 0 |
| controles | 100.0 % | 2/2 | 2/2 | 0/2 | 0 |
| dominio | 100.0 % | 8/8 | 2/2 | 1/3 | 1 |
| fuera_dominio | 100.0 % | 8/8 | 4/4 | 0/4 | 0 |
| mala_calidad | 100.0 % | 12/12 | 6/6 | 0/6 | 0 |

La concordancia compara estado y palabra de los glifos entregados. Una intervención es un intento fallido de entregar una respuesta. Una sesión corregida tuvo al menos un intento fallido y acabó con una entrega válida. El verificador comprueba el contenido estructurado de cada glifo. El texto libre del mensaje queda en el registro.

## Ejemplos rastreables

- ambiguo/e-kipisi, `e-1764581236.png` (e/e-1764581236). Etiqueta e. ResNet dio aceptada, e, confianza 0.9854. El agente dio aceptada, e. [Registro, posición 1](registros/20261203-152128-0b8c6dd1474a.jsonl)
- controles/relleno, `relleno.png` (relleno). Etiqueta sin palabra esperada. ResNet dio rechazada, sin palabra, confianza None. El agente dio rechazada, sin palabra. [Registro, posición 1](registros/20261203-152443-6b35cb53dfcf.jsonl)
- dominio/limpio, `jaki-1665506938.png` (jaki/jaki-1665506938). Etiqueta jaki. ResNet dio dudosa, jaki, confianza 0.6219. El agente dio dudosa, jaki. [Registro, posición 1](registros/20261203-152528-5735dfa37e1d.jsonl)
- fuera_dominio/dibujos, `dibujo_casa.png` (casa). Etiqueta sin palabra esperada. ResNet dio aceptada, tomo, confianza 1.0. El agente dio aceptada, tomo. [Registro, posición 1](registros/20261203-152822-220622a3b4a7.jsonl)
- mala_calidad/borroso, `borroso_01.png` (jaki/jaki-1665506938). Etiqueta jaki. ResNet dio dudosa, li, confianza 0.5234. El agente dio dudosa, li. [Registro, posición 1](registros/20261203-153053-8f665487a6c7.jsonl)
- fuera_dominio/simbolos, `simbolos_01.png` (A7). Etiqueta sin palabra esperada. ResNet dio rechazada, sin palabra, confianza 0.2352. El agente dio rechazada, sin palabra. [Registro, posición 1](registros/20261203-153012-fc160ada963a.jsonl)

La corrida queda pendiente de fotos de glifos manuscritos en papel.

A7 corresponde a una recreación tipográfica. Su resultado caracteriza esta imagen específica.

Los JSONL de cada sesión se enlazan en [sesiones.csv](sesiones.csv).
