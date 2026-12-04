# Diagnóstico de ResNet18

Se evaluaron 134 entradas con semilla de muestreo 2026.

| Escenario | Variante | Sistema | N | Aceptadas | Dudosas | Rechazadas | Sin entrega | Cobertura | Errores aceptados | Riesgo | Exactitud sobre aceptadas etiquetadas |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ambiguo | todas | resnet | 32 | 23 | 8 | 1 | — | 71.9 % | 3 | 13.0 % | 87.0 % |
| ambiguo | e-kipisi | resnet | 8 | 7 | 1 | 0 | — | 87.5 % | 0 | 0.0 % | 100.0 % |
| ambiguo | incompleto | resnet | 8 | 2 | 6 | 0 | — | 25.0 % | 1 | 50.0 % | 50.0 % |
| ambiguo | ku-pu | resnet | 8 | 7 | 1 | 0 | — | 87.5 % | 2 | 28.6 % | 71.4 % |
| ambiguo | monsi-sinpin | resnet | 8 | 7 | 0 | 1 | — | 87.5 % | 0 | 0.0 % | 100.0 % |
| controles | todas | resnet | 2 | 0 | 0 | 2 | — | 0.0 % | 0 | — | — |
| controles | relleno | resnet | 1 | 0 | 0 | 1 | — | 0.0 % | 0 | — | — |
| controles | vacio | resnet | 1 | 0 | 0 | 1 | — | 0.0 % | 0 | — | — |
| dominio | todas | resnet | 24 | 22 | 2 | 0 | — | 91.7 % | 0 | 0.0 % | 100.0 % |
| dominio | limpio | resnet | 24 | 22 | 2 | 0 | — | 91.7 % | 0 | 0.0 % | 100.0 % |
| fuera_dominio | todas | resnet | 28 | 7 | 10 | 11 | — | 25.0 % | 7 | 100.0 % | — |
| fuera_dominio | dibujos | resnet | 4 | 2 | 0 | 2 | — | 50.0 % | 2 | 100.0 % | — |
| fuera_dominio | letras | resnet | 8 | 0 | 5 | 3 | — | 0.0 % | 0 | — | — |
| fuera_dominio | numeros | resnet | 8 | 1 | 4 | 3 | — | 12.5 % | 1 | 100.0 % | — |
| fuera_dominio | simbolos | resnet | 8 | 4 | 1 | 3 | — | 50.0 % | 4 | 100.0 % | — |
| mala_calidad | todas | resnet | 48 | 16 | 16 | 16 | — | 33.3 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | borroso | resnet | 8 | 1 | 3 | 4 | — | 12.5 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | cortado | resnet | 8 | 6 | 2 | 0 | — | 75.0 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | fino | resnet | 8 | 0 | 0 | 8 | — | 0.0 % | 0 | — | — |
| mala_calidad | grueso | resnet | 8 | 4 | 3 | 1 | — | 50.0 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | rotado | resnet | 8 | 2 | 5 | 1 | — | 25.0 % | 0 | 0.0 % | 100.0 % |
| mala_calidad | ruido | resnet | 8 | 3 | 3 | 2 | — | 37.5 % | 0 | 0.0 % | 100.0 % |

La cobertura cuenta solo las aceptadas sobre el total. El riesgo divide los errores aceptados por las aceptadas. Aceptar una palabra para una entrada fuera de dominio cuenta como error. La exactitud se calcula entre las aceptadas con etiqueta. El símbolo — indica que la medida carece de denominador o no aplica. Las dudosas pueden incluir una candidata.

Esta corrida mide solo el clasificador calibrado.

## Ejemplos

- ambiguo/incompleto, `incompleto_05.png` (nanpa/nanpa-1742510513). Etiqueta nanpa. ResNet dio aceptada, pipi, confianza 0.9853.
- controles/relleno, `relleno.png` (relleno). Etiqueta sin palabra esperada. ResNet dio rechazada, sin palabra, confianza None.
- dominio/limpio, `jaki-1665506938.png` (jaki/jaki-1665506938). Etiqueta jaki. ResNet dio dudosa, jaki, confianza 0.6219.
- fuera_dominio/dibujos, `dibujo_casa.png` (casa). Etiqueta sin palabra esperada. ResNet dio aceptada, tomo, confianza 1.0.
- mala_calidad/borroso, `borroso_01.png` (jaki/jaki-1665506938). Etiqueta jaki. ResNet dio dudosa, li, confianza 0.5234.
- fuera_dominio/simbolos, `simbolos_01.png` (A7). Etiqueta sin palabra esperada. ResNet dio rechazada, sin palabra, confianza 0.2352.

La corrida queda pendiente de fotos de glifos manuscritos en papel.

A7 corresponde a una recreación tipográfica. Su resultado caracteriza esta imagen específica.
