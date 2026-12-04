"""Ejecuta el agente de Etapa 3 y obtiene métricas de sus registros."""
import argparse
import csv
import hashlib
import json
import os
import platform
import sys
from importlib.metadata import version
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory

from casos import RAIZ, SPLITS, construir
from informe import resumir, escribir_informe

sys.path.insert(0, str(RAIZ / "Etapa_3/agente"))
from agente import MODELO, correr_agente, ollama
from clasificador import CALIBRACION, PESOS, ClasificadorGlifos
import torch

PEDIDO = "¿Qué dicen estos glifos?"


def sha(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def guardar_csv(ruta, filas):
    if filas:
        with ruta.open("w", newline="", encoding="utf-8") as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]))
            escritor.writeheader()
            escritor.writerows(filas)


def muestra_agente(casos):
    """Submuestra por variante para ejecutar el agente con un presupuesto menor."""
    muestra = []
    ordenados = sorted(casos, key=lambda c: (c.escenario, c.variante))
    for (escenario, variante), grupo in groupby(ordenados, lambda c: (c.escenario, c.variante)):
        grupo = list(grupo)
        if variante in ("papel", "A7_original"):
            muestra.extend(grupo)
        elif escenario == "dominio":
            muestra.extend(grupo[:8])
        elif escenario == "ambiguo" and variante != "incompleto":
            # La generación agrega cuatro casos por cada clase del par.
            muestra.extend((grupo[0], grupo[4]))
        else:
            muestra.extend(grupo[:2])
    return muestra


def validar(args):
    if not args.solo_resnet:
        # El cliente usa Ollama local. Las etiquetas se usan solo al calcular métricas.
        modelo = next((m for m in ollama.list().models if m.model == MODELO), None)
        if modelo is None:
            raise SystemExit(f"Falta {MODELO} en Ollama. Ejecuta ollama pull {MODELO}.")
    with TemporaryDirectory(prefix="glifos-validacion-") as temporal:
        casos = construir(Path(temporal), args.seed, args.fotos, args.a7)
        if args.muestra_agente:
            casos = muestra_agente(casos)
        args.salida.mkdir(parents=True, exist_ok=False)
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        clf = ClasificadorGlifos()
        config = {
            "modo": "resnet" if args.solo_resnet else "agente",
            "modelo": None if args.solo_resnet else MODELO,
            "modelo_digest": None if args.solo_resnet else modelo.digest,
            "seed_muestreo": args.seed, "glifos_por_sesion": args.lote,
            "muestra_agente": args.muestra_agente,
            "pensar": False, "temperatura_llm": 0, "pedido": PEDIDO,
            "pesos_sha256": sha(PESOS), "calibracion_sha256": sha(CALIBRACION),
            "splits_sha256": sha(SPLITS), "calibracion": clf.calibracion,
            "dispositivo_resnet": str(clf.device), "python": platform.python_version(),
            "paquetes": {p: version(p) for p in ("torch", "torchvision", "ollama", "numpy", "pillow")},
            "n_previsto": len(casos), "fotos": bool(args.fotos), "a7_original": bool(args.a7),
        }
        (args.salida / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False),
                                               encoding="utf-8")
        filas = []
        sesiones = []
        casos = sorted(casos, key=lambda c: (c.escenario, c.variante))
        for (escenario, variante), grupo in groupby(casos, lambda c: (c.escenario, c.variante)):
            grupo = list(grupo)
            for i in range(0, len(grupo), args.lote):
                lote = grupo[i:i + args.lote]
                imagenes = [caso.imagen for caso in lote]
                entrega = {}
                herramienta = {}
                archivo = ""
                if not args.solo_resnet:
                    final, herramienta, ruta = correr_agente(
                        imagenes, PEDIDO, clf, directorio_registros=args.salida / "registros")
                    archivo = ruta.relative_to(args.salida).as_posix()
                    eventos = [json.loads(linea) for linea in ruta.read_text(encoding="utf-8").splitlines()]
                    entrega = {g["posicion"]: g for g in final["glifos"]} if final else {}
                    intentos = [e for e in eventos if e["evento"] == "verificador"]
                    sesiones.append({
                        "escenario": escenario, "variante": variante, "registro": archivo,
                        "n": len(lote), "motivo": eventos[-1]["motivo"],
                        "intentos": len(intentos),
                        "intervenciones": sum(not e["ok"] for e in intentos),
                        "primera_entrega_valida": int(bool(intentos) and intentos[0]["ok"]),
                    })
                for pos, caso in enumerate(lote, 1):
                    # Completa el comparador incluso si el agente omitió la llamada.
                    base = herramienta[pos] if pos in herramienta else clf.clasificar(caso.imagen)
                    respuesta = entrega.get(pos, {})
                    candidatas = base["candidatas"]
                    filas.append({
                        "escenario": escenario, "variante": variante, "registro": archivo,
                        "posicion": pos, "archivo": caso.imagen.name, "sha256": sha(caso.imagen),
                        "origen": caso.origen, "etiqueta": caso.etiqueta,
                        "clasificada_por_agente": int(pos in herramienta) if archivo else None,
                        "estado_resnet": base["estado"], "palabra_resnet": base["palabra"],
                        "top1_resnet": candidatas[0]["palabra"] if candidatas else None,
                        "confianza": base["confianza"], "motivo_resnet": base["motivo"],
                        "estado_agente": respuesta.get("estado", "sin_entrega") if archivo else None,
                        "palabra_agente": respuesta.get("palabra"),
                    })
                guardar_csv(args.salida / "glifos.csv", filas)
                guardar_csv(args.salida / "sesiones.csv", sesiones)
                print(f"{escenario}/{variante} · {len(filas)}/{len(casos)}", flush=True)
        resumen = resumir(filas, sesiones)
        guardar_csv(args.salida / "metricas.csv", resumen)
        escribir_informe(args.salida, resumen, filas, sesiones, config)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", required=True, type=Path, help="directorio nuevo de resultados")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--lote", type=int, default=8, choices=range(1, 13))
    parser.add_argument("--fotos", type=Path, help="CSV con columnas archivo,palabra; rutas relativas al CSV")
    parser.add_argument("--a7", type=Path, help="imagen A7 original, si está disponible")
    parser.add_argument("--solo-resnet", action="store_true", help="comparador diagnóstico independiente")
    parser.add_argument("--muestra-agente", action="store_true", help="submuestra de cada variante")
    validar(parser.parse_args())


if __name__ == "__main__":
    main()
