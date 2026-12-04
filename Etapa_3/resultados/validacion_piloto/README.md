# Sesión piloto de ocho glifos

Primera sesión del diseño de 134 entradas, conservada por su evidencia de corrección. El diseño completo se interrumpió tras esta sesión por el tiempo de inferencia local. Los resultados de la corrida corta del agente se miden aparte.

Qwen3 llamó a ResNet para las posiciones 1 a 5. En el primer intento de entrega, marcó como rechazadas las posiciones 6 a 8 sin haberlas clasificado. El verificador indicó la omisión en cada posición. Qwen3 llamó a la herramienta para las tres posiciones restantes y entregó una segunda respuesta, que pasó la verificación. El estado y la palabra finales coincidieron con ResNet para los ocho glifos. Se aceptaron siete, todos correctos, y un `kipisi` quedó dudoso.

La sesión tuvo una intervención en dos intentos de entrega. [Registro JSONL](registros/20261203-151638-f9a2a55cc732.jsonl)
