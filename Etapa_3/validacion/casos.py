"""Genera casos de evaluación sin modificar la partición de prueba."""
import csv
import random
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parents[2]
ETAPA2 = RAIZ / "Etapa_2"
RAW = ETAPA2 / "sitelen-pona-handwritten-png-samples"
SPLITS = ETAPA2 / "data/processed/splits.csv"
PARES = (("ku", "pu"), ("e", "kipisi"), ("monsi", "sinpin"))
DEGRADACIONES = ("ruido", "borroso", "rotado", "cortado", "grueso", "fino")


@dataclass(frozen=True)
class Caso:
    escenario: str
    variante: str
    imagen: Path
    etiqueta: str | None
    origen: str


def seleccionar(seed):
    rng = random.Random(seed)
    with SPLITS.open(encoding="utf-8", newline="") as archivo:
        test = sorted((f for f in csv.DictReader(archivo) if f["split"] == "test"),
                      key=lambda f: f["id"])
    pares = {palabra for par in PARES for palabra in par}
    disponibles = sorted({f["clase"] for f in test} - pares)
    normales = [rng.choice([f for f in test if f["clase"] == palabra])
                for palabra in rng.sample(disponibles, 24)]
    ambiguos = []
    for par in PARES:
        for palabra in par:
            ambiguos.extend((f, "-".join(par)) for f in
                             rng.sample([f for f in test if f["clase"] == palabra], 4))
    return normales, ambiguos


def lienzo(fila):
    """Centra la tinta original con margen para aplicar las perturbaciones."""
    with Image.open(RAW / (fila["id"] + ".png")) as imagen:
        rgba = imagen.convert("RGBA")
    alfa = rgba.getchannel("A")
    tinta = alfa if alfa.getextrema()[0] < 250 else rgba.convert("L").point(lambda x: 255 - x)
    tinta = tinta.crop(tinta.point(lambda x: 255 if x > 32 else 0).getbbox())
    tinta.thumbnail((96, 96), Image.Resampling.LANCZOS)
    salida = Image.new("L", (128, 128), 255)
    salida.paste(0, ((128 - tinta.width) // 2, (128 - tinta.height) // 2), tinta)
    return salida


def degradar(imagen, variante, rng):
    if variante == "ruido":
        x = np.asarray(imagen, dtype=np.float32)
        return Image.fromarray(np.clip(x + rng.normal(0, 40, x.shape), 0, 255).astype("uint8"))
    if variante == "borroso":
        return imagen.filter(ImageFilter.GaussianBlur(4))
    if variante == "rotado":
        return imagen.rotate(35, resample=Image.Resampling.BICUBIC, fillcolor=255)
    if variante in ("grueso", "fino"):
        filtro = ImageFilter.MinFilter(9) if variante == "grueso" else ImageFilter.MaxFilter(5)
        return imagen.filter(filtro)
    x0, y0, x1, y1 = imagen.point(lambda x: 255 if x < 223 else 0).getbbox()
    fraccion = 0.50 if variante == "incompleto" else 0.22
    imagen.paste(255, (x1 - max(1, round((x1 - x0) * fraccion)), y0, imagen.width, y1))
    return imagen


def fuera_dominio(directorio):
    fuente = ImageFont.load_default(size=72)
    for variante, simbolos in (("letras", "ABKMSTXZ"), ("numeros", "01245789"),
                               ("simbolos", ("A7", "?!", "@", "#", "$", "%", "+", "="))):
        for i, simbolo in enumerate(simbolos, 1):
            imagen = Image.new("L", (128, 128), 255)
            dibujo = ImageDraw.Draw(imagen)
            x0, y0, x1, y1 = dibujo.textbbox((0, 0), simbolo, font=fuente)
            dibujo.text(((128 - x1 - x0) / 2, (128 - y1 - y0) / 2), simbolo, fill=0, font=fuente)
            ruta = directorio / f"{variante}_{i:02}.png"
            imagen.save(ruta)
            yield Caso("fuera_dominio", variante, ruta, None, simbolo)
    trazos = {
        "casa": [(20, 60), (64, 22), (108, 60), (96, 60), (96, 106), (32, 106), (32, 60), (20, 60)],
        "rayo": [(66, 15), (34, 70), (61, 70), (49, 112), (95, 53), (67, 53), (82, 15)],
        "estrella": [(64, 15), (75, 52), (115, 52), (82, 75), (95, 111), (64, 89),
                     (33, 111), (46, 75), (13, 52), (53, 52), (64, 15)],
        "flecha": [(26, 63), (103, 63), (76, 35), (103, 63), (76, 91)],
    }
    for nombre, puntos in trazos.items():
        imagen = Image.new("L", (128, 128), 255)
        ImageDraw.Draw(imagen).line(puntos, fill=0, width=6, joint="curve")
        ruta = directorio / f"dibujo_{nombre}.png"
        imagen.save(ruta)
        yield Caso("fuera_dominio", "dibujos", ruta, None, nombre)


def construir(directorio, seed, fotos=None, a7=None):
    normales, ambiguos = seleccionar(seed)
    rng = np.random.default_rng(seed)
    casos = [Caso("dominio", "limpio", RAW / (f["id"] + ".png"), f["clase"], f["id"])
             for f in normales]
    casos.extend(Caso("ambiguo", par, RAW / (f["id"] + ".png"), f["clase"], f["id"])
                 for f, par in ambiguos)

    for variante in ("incompleto", *DEGRADACIONES):
        for i, fila in enumerate(normales[:8], 1):
            ruta = directorio / f"{variante}_{i:02}.png"
            degradar(lienzo(fila), variante, rng).save(ruta)
            escenario = "ambiguo" if variante == "incompleto" else "mala_calidad"
            casos.append(Caso(escenario, variante, ruta, fila["clase"], fila["id"]))

    casos.extend(fuera_dominio(directorio))
    for nombre, valor in (("vacio", 255), ("relleno", 0)):
        ruta = directorio / f"{nombre}.png"
        Image.new("L", (128, 128), valor).save(ruta)
        casos.append(Caso("controles", nombre, ruta, None, nombre))
    if a7:
        casos.append(Caso("fuera_dominio", "A7_original", a7, None, "A7"))
    if fotos:
        with fotos.open(encoding="utf-8-sig", newline="") as archivo:
            palabras = palabras_dataset()
            for fila in csv.DictReader(archivo):
                ruta, etiqueta = fotos.parent / fila["archivo"], fila["palabra"].strip()
                if etiqueta not in palabras:
                    raise ValueError(f"Etiqueta de papel fuera del vocabulario: {etiqueta}")
                casos.append(Caso("mala_calidad", "papel", ruta, etiqueta, "foto_aportada"))
    for caso in casos:
        if not caso.imagen.is_file():
            raise FileNotFoundError(caso.imagen)
    return casos


def palabras_dataset():
    with SPLITS.open(encoding="utf-8", newline="") as archivo:
        return {f["clase"] for f in csv.DictReader(archivo)}
