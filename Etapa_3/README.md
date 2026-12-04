# Etapa 3: agente

En esta etapa integramos la ResNet18 de la Etapa 2 en un agente. El agente es un LLM que corre local con Ollama (`qwen3:8b`) y no ve las imágenes: para saber qué dice cada glifo tiene que llamar a nuestro clasificador como herramienta. El clasificador tiene la confianza calibrada y marca cada glifo como aceptado, dudoso o rechazado. Antes de mostrar la respuesta, un verificador revisa que el LLM no use palabras rechazadas ni invente palabras que el clasificador no dio. Cada sesión queda registrada en `Etapa_3/resultados/registros/`.

## Cómo correr la Etapa 3

Todos los comandos se corren desde la raíz del repo.

### Instalación

Entorno de Python (el mismo de la Etapa 2):

Mac:
```
python3.13 -m venv .venv-tf
source .venv-tf/bin/activate
pip install -r requirements.txt
```

Windows:
```
py -3.13 -m venv .venv-tf
.venv-tf\Scripts\activate
pip install -r requirements.txt
```

Ollama:

Mac:
```
brew install ollama
ollama serve
```
(`ollama serve` se deja abierto en otra terminal.)

Windows: descargar e instalar desde <https://ollama.com/download>, o:
```
winget install Ollama.Ollama
```
En Windows queda corriendo solo después de instalarlo.

Después, en los dos, bajar el modelo (unos 5 GB, una sola vez):
```
ollama pull qwen3:8b
```

### Correr el agente

Demo con un glifo de test de cada palabra:
```
python Etapa_3/agente/agente.py --demo mi moku e kili
```

Con imágenes propias, en orden de lectura:
```
python Etapa_3/agente/agente.py glifo1.png glifo2.png
```

Con otro modelo de Ollama o con razonamiento activado (más lento):
```
python Etapa_3/agente/agente.py --demo mi moku e kili --modelo qwen3:14b --pensar
```

### Correr cada paso por separado

Etapa_3/herramienta/calibrar.py (temperatura y umbrales; solo hay que repetirlo si cambian los pesos):
```
python Etapa_3/herramienta/calibrar.py
```

Etapa_3/herramienta/clasificador.py (el clasificador solo, sin LLM):
```
python Etapa_3/herramienta/clasificador.py Etapa_2/sitelen-pona-handwritten-png-samples/mi/mi-1668291516.png
```

### Resultados

Quedan en `Etapa_3/resultados/`: calibración (`calibracion.md`), figuras de confiabilidad y riesgo frente a cobertura (`figuras/`) y los registros de cada sesión del agente (`registros/`). La temperatura, los umbrales y el hash de los pesos están en `Etapa_3/herramienta/calibracion.json`. Los pesos que usa el agente están en `Etapa_3/modelos/`.

## Validación del agente

El protocolo, los comandos y el esquema de evidencia están en [Parte 2. Validación del agente](validacion/README.md).
