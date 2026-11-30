# Calibración de la herramienta (ResNet18 aug, semilla 0)

Temperatura ajustada en validación: **T = 1.74**. Umbrales sobre la confianza calibrada: aceptar ≥ **0.8882** (riesgo ≤ 1 % entre las aceptadas en validación), rechazar < **0.2702** (percentil 1 de la confianza en validación).

| Partición | Top-1 | NLL antes → después | ECE antes → después |
|---|---|---|---|
| val | 96.17 % | 0.271 → 0.206 | 2.36 % → 1.07 % |
| test | 97.83 % | 0.117 → 0.101 | 1.24 % → 1.00 % |

Reparto por estado (exactitud del top-1 dentro de cada estado):

| Partición | Aceptada | Dudosa | Rechazada | Errores que pasan como aceptada |
|---|---|---|---|---|
| val | 91.09 % (exactitud 99.04 %) | 7.87 % (exactitud 73.61 %) | 1.04 % (exactitud 15.79 %) | 16 (22.86 % de los errores) |
| test | 94.12 % (exactitud 99.55 %) | 5.19 % (exactitud 77.55 %) | 0.69 % (exactitud 15.38 %) | 8 (19.51 % de los errores) |

Verificación del pipeline:

- Preprocesamiento desde el PNG: 300 de 300 imágenes idénticas a `glifos64.npz` (diferencia máxima 0).
- Top-1 en test igual a `resnet18_aug_seed0.csv` de la Etapa 2 en 100.00 % de 1887 glifos.

Figuras: `figuras/confiabilidad_test.png`, `figuras/riesgo_cobertura_test.png`.
