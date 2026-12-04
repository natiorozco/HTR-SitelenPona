"""Agente que lee los glifos de sitelen pona usando un LLM local (Ollama) con tool calling.

El LLM no ve las imágenes (nosotros las clasificamos)

Para saber qué dice cada glifo tiene que llamar a clasificar_glifo,
que es nuestra ResNet18 de la Etapa 2 con la confianza calibrada, y entrega su lectura con
entregar_respuesta. Antes de mostrar la respuesta, un verificador revisa que la lectura
coincida con ResNet: no puede usar una palabra rechazada, subir una dudosa a
aceptada ni inventar una palabra que no estaba entre las candidatas. Si se equivoca, le
devolvemos los errores para que corrija. Todo queda registrado en resultados/registros/.

    python Etapa_3/agente/agente.py --demo mi moku e kili
    python Etapa_3/agente/agente.py glifo1.png glifo2.png
"""

import argparse
import csv
import hashlib
import json
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import ollama

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "herramienta"))
from clasificador import ETAPA2, ETAPA3, PROCESSED_DIR, ClasificadorGlifos  # noqa: E402

MODELO = "qwen3:8b"
MAX_ITERACIONES = 15
MAX_REINTENTOS_VERIFICADOR = 3
REGISTROS = ETAPA3 / "resultados" / "registros"
RAW_DIR = ETAPA2 / "sitelen-pona-handwritten-png-samples"

# el agente puede ser más cauto que la ResNet, nunca menos
CAUTELA = {"aceptada": 0, "dudosa": 1, "rechazada": 2}

SISTEMA = """Eres un asistente que reconoce glifos manuscritos de sitelen pona, el sistema de escritura \
de toki pona, donde cada glifo es una palabra.

No puedes ver las imágenes. La única forma de saber qué dice un glifo es llamar a la herramienta \
clasificar_glifo con su posición. Clasifica todos los glifos antes de responder.

La herramienta devuelve un estado según la confianza calibrada del modelo:
- "aceptada": puedes dar la palabra.
- "dudosa": el modelo no está seguro. Marca el glifo como dudosa y menciona las candidatas más \
probables con su probabilidad. Puedes elegir una candidata distinta de la primera si el orden de las \
palabras lo justifica, pero debe seguir como dudosa y debes explicar por qué en la nota.
- "rechazada": el modelo no reconoce el glifo (puede no ser sitelen pona, estar vacío o ser ilegible). \
No adivines: la palabra es null y explica al usuario qué pasó.

Termina siempre llamando a entregar_respuesta una sola vez, con un elemento por glifo. El mensaje es \
para el usuario: en español, breve y honesto sobre lo que no se pudo reconocer."""

HERRAMIENTAS = [
    {"type": "function", "function": {
        "name": "clasificar_glifo",
        "description": ("Clasifica el glifo de la posición indicada con la ResNet18 del proyecto. Devuelve "
                        "el estado (aceptada, dudosa o rechazada), la palabra más probable (null si se "
                        "rechaza), la confianza calibrada, las 5 candidatas con su probabilidad y el motivo."),
        "parameters": {
            "type": "object",
            "properties": {"posicion": {"type": "integer", "description": "Posición del glifo, desde 1."}},
            "required": ["posicion"],
        },
    }},
    {"type": "function", "function": {
        "name": "entregar_respuesta",
        "description": ("Entrega la lectura final al usuario, un elemento por glifo y en orden. Un "
                        "verificador revisa que cada palabra y estado sean coherentes con clasificar_glifo; "
                        "si algo no cuadra, devuelve los errores para que los corrijas."),
        "parameters": {
            "type": "object",
            "properties": {
                "glifos": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "posicion": {"type": "integer"},
                            "palabra": {"type": ["string", "null"],
                                        "description": "Palabra en toki pona, o null si se rechaza."},
                            "estado": {"type": "string", "enum": ["aceptada", "dudosa", "rechazada"]},
                            "nota": {"type": "string", "description": "Explicación breve; vacía si es aceptada."},
                        },
                        "required": ["posicion", "palabra", "estado", "nota"],
                    },
                },
                "mensaje": {"type": "string", "description": "Mensaje final para el usuario, en español."},
            },
            "required": ["glifos", "mensaje"],
        },
    }},
]


class Registro:

    def __init__(self, directorio=REGISTROS):
        directorio.mkdir(parents=True, exist_ok=True)
        sello = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.path = directorio / f"{sello}-{uuid4().hex[:12]}.jsonl"
        self.f = open(self.path, "x", encoding="utf-8")

    def __call__(self, evento, **datos):
        fila = {"t": datetime.now().isoformat(timespec="milliseconds"), "evento": evento, **datos}
        self.f.write(json.dumps(fila, ensure_ascii=False, default=str) + "\n")
        self.f.flush()

    def cerrar(self):
        self.f.close()


def normalizar_entrega(entrada):
    glifos = entrada.get("glifos")
    if isinstance(glifos, str):
        try:
            glifos = json.loads(glifos)
        except json.JSONDecodeError:
            return None, ["'glifos' debe ser un arreglo de objetos"]
    if not isinstance(glifos, list) or not all(isinstance(g, dict) for g in glifos):
        return None, ["'glifos' debe ser un arreglo de objetos"]
    limpios = []
    for g in glifos:
        try:
            posicion = int(g["posicion"])
        except (KeyError, TypeError, ValueError):
            return None, [f"cada glifo necesita una 'posicion' entera: {g}"]
        palabra = g.get("palabra")
        if isinstance(palabra, str) and palabra.strip().lower() in ("", "null", "none"):
            palabra = None
        estado = str(g.get("estado", "")).strip().lower()
        if estado not in CAUTELA:
            return None, [f"posición {posicion}: estado '{estado}' no válido; usa aceptada, dudosa o rechazada"]
        limpios.append({"posicion": posicion, "palabra": palabra, "estado": estado, "nota": str(g.get("nota", ""))})
    return {"glifos": limpios, "mensaje": str(entrada.get("mensaje", ""))}, []


def verificar(entrega, clasificaciones, n):
    errores = []
    posiciones = [g["posicion"] for g in entrega["glifos"]]
    if sorted(posiciones) != list(range(1, n + 1)):
        errores.append(f"debe haber exactamente un elemento por posición 1..{n}; llegaron {posiciones}")
    for g in entrega["glifos"]:
        p = g["posicion"]
        c = clasificaciones.get(p)
        if c is None:
            errores.append(f"posición {p}: no se llamó a clasificar_glifo")
            continue
        if CAUTELA[g["estado"]] < CAUTELA[c["estado"]]:
            errores.append(f"posición {p}: el clasificador dio '{c['estado']}' y se entregó '{g['estado']}'")
        if g["estado"] == "rechazada" and g["palabra"] is not None:
            errores.append(f"posición {p}: un glifo rechazado no puede llevar palabra")
        if g["estado"] != "rechazada" and g["palabra"] is None:
            errores.append(f"posición {p}: si no hay palabra, el estado debe ser 'rechazada'")
        if g["palabra"] is not None:
            candidatas = [x["palabra"] for x in c["candidatas"]]
            if g["palabra"] not in candidatas:
                errores.append(f"posición {p}: '{g['palabra']}' no está entre las candidatas {candidatas}")
            elif g["palabra"] != c["palabra"] and g["estado"] == "aceptada":
                errores.append(f"posición {p}: si se cambia la palabra del clasificador, debe ir como 'dudosa'")
    return errores


def ejecutar_herramienta(nombre, entrada, imagenes, clf, clasificaciones, registro):
    if nombre == "clasificar_glifo":
        try:
            p = int(entrada["posicion"])
        except (KeyError, TypeError, ValueError):
            return "error: falta 'posicion' (entero desde 1)", None
        if not 1 <= p <= len(imagenes):
            return f"error: posición {p} fuera de rango, hay {len(imagenes)} glifos", None
        t0 = time.perf_counter()
        r = {"posicion": p, **clf.clasificar(imagenes[p - 1])}
        clasificaciones[p] = r
        registro("herramienta", nombre=nombre, entrada=entrada, salida=r,
                 ms=round(1000 * (time.perf_counter() - t0), 1))
        return json.dumps(r, ensure_ascii=False), None

    if nombre == "entregar_respuesta":
        entrega, errores = normalizar_entrega(entrada)
        if not errores:
            errores = verificar(entrega, clasificaciones, len(imagenes))
        registro("verificador", entrada=entrada, ok=not errores, errores=errores)
        if errores:
            return "La respuesta no pasó el verificador. Corrige y vuelve a llamar a entregar_respuesta:\n- " \
                   + "\n- ".join(errores), None
        return "Respuesta aceptada por el verificador.", entrega

    return f"error: herramienta desconocida '{nombre}'", None


def correr_agente(imagenes, pedido, clf, modelo=MODELO, pensar=False, directorio_registros=REGISTROS):
    registro = Registro(directorio_registros)
    registro("inicio", modelo=modelo, pensar=pensar, pedido=pedido,
             temperatura=clf.calibracion["temperatura"], umbrales=clf.calibracion["umbrales"],
             imagenes=[{"posicion": i + 1, "archivo": Path(x).name,
                        "sha256": hashlib.sha256(Path(x).read_bytes()).hexdigest() if Path(x).is_file() else None}
                       for i, x in enumerate(imagenes)])

    lista = "\n".join(f"- Glifo {i + 1}" for i in range(len(imagenes)))
    mensajes = [{"role": "system", "content": SISTEMA},
                {"role": "user", "content": f"{pedido}\n\nHay {len(imagenes)} glifo(s), en orden de lectura:\n{lista}"}]
    clasificaciones, entrega, rechazos = {}, None, 0

    for iteracion in range(1, MAX_ITERACIONES + 1):
        t0 = time.perf_counter()
        r = ollama.chat(model=modelo, messages=mensajes, tools=HERRAMIENTAS, think=pensar,
                        options={"temperature": 0})
        llamadas = r.message.tool_calls or []
        registro("modelo", iteracion=iteracion, s=round(time.perf_counter() - t0, 2),
                 tokens={"entrada": r.prompt_eval_count, "salida": r.eval_count},
                 texto=r.message.content,
                 llamadas=[{"nombre": c.function.name, "entrada": c.function.arguments} for c in llamadas])
        mensajes.append(r.message)

        if not llamadas:
            mensajes.append({"role": "user", "content": "Para terminar, llama a entregar_respuesta."})
            continue

        for c in llamadas:
            texto, final = ejecutar_herramienta(c.function.name, dict(c.function.arguments or {}),
                                                imagenes, clf, clasificaciones, registro)
            mensajes.append({"role": "tool", "tool_name": c.function.name, "content": texto})
            if final is not None:
                entrega = final
            elif c.function.name == "entregar_respuesta":
                rechazos += 1
        if entrega is not None:
            registro("fin", motivo="entregada", entrega=entrega)
            break
        if rechazos >= MAX_REINTENTOS_VERIFICADOR:
            registro("fin", motivo="verificador_agotado")
            break
    else:
        registro("fin", motivo="max_iteraciones")

    registro.cerrar()
    return entrega, clasificaciones, registro.path


def imagenes_demo(palabras, seed=0):
    with open(PROCESSED_DIR / "splits.csv") as f:
        filas = [r for r in csv.DictReader(f) if r["split"] == "test"]
    rng = random.Random(seed)
    rutas = []
    for w in palabras:
        opciones = sorted(r["id"] for r in filas if r["clase"] == w)
        if not opciones:
            sys.exit(f"no hay glifos de test para '{w}'")
        rutas.append(RAW_DIR / f"{rng.choice(opciones)}.png")
    return rutas


def mostrar(entrega, clasificaciones, path_registro):
    if entrega is None:
        print("El agente no entregó una respuesta verificada. Revisa el registro.")
    else:
        marca = {"aceptada": "", "dudosa": " (?)", "rechazada": ""}
        print("\nLectura: " + " ".join((g["palabra"] or "[?]") + marca[g["estado"]] for g in entrega["glifos"]) + "\n")
        for g in entrega["glifos"]:
            c = clasificaciones[g["posicion"]]
            conf = "—" if c["confianza"] is None else f"{c['confianza']:.2f}"
            print(f"  {g['posicion']:>2}. {c['imagen']:<32} {str(g['palabra']):<16} {g['estado']:<10} "
                  f"conf {conf}  {g['nota']}")
        print(f"\n{entrega['mensaje']}")
    print(f"\nRegistro: {path_registro}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("imagenes", nargs="*", help="rutas a las imágenes, en orden de lectura")
    parser.add_argument("--demo", nargs="+", metavar="PALABRA", help="usa un glifo de test de cada palabra")
    parser.add_argument("--pedido", default="¿Qué dicen estos glifos?")
    parser.add_argument("--modelo", default=MODELO, help="modelo de Ollama (por defecto qwen3:8b)")
    parser.add_argument("--pensar", action="store_true", help="activa el razonamiento del modelo (más lento)")
    args = parser.parse_args()

    imagenes = imagenes_demo(args.demo) if args.demo else [Path(x) for x in args.imagenes]
    if not imagenes:
        parser.error("da al menos una imagen o usa --demo")
    try:
        ollama.show(args.modelo)
    except ollama.ResponseError:
        sys.exit(f"Ollama no tiene el modelo {args.modelo}. Córrelo con: ollama pull {args.modelo}")
    except ConnectionError:
        sys.exit("No se pudo conectar con Ollama. Abre la app de Ollama o corre: ollama serve")

    clf = ClasificadorGlifos()
    entrega, clasificaciones, path_registro = correr_agente(imagenes, args.pedido, clf, args.modelo, args.pensar)
    mostrar(entrega, clasificaciones, path_registro)


if __name__ == "__main__":
    main()
