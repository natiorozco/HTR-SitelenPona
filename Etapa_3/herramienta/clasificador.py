"""ResNet18 con aumento de la Etapa 2 (semilla 0)

mismo preprocesamiento de prepare.py y los mismos filtros de calidad del dataset
la confianza se calibra con la temperatura y los umbrales de calibrar.py, y con eso cada glifo queda como
aceptada, dudosa o rechazada.

    python Etapa_3/herramienta/clasificador.py glifo.png
"""

import json
import re
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torchvision.models import resnet18

ETAPA3 = Path(__file__).resolve().parents[1]
ETAPA2 = ETAPA3.parent / "Etapa_2"
sys.path.insert(0, str(ETAPA2 / "data"))
from prepare import INK_THRESHOLD, MARGIN, MAX_INK_FRAC  # noqa: E402

PROCESSED_DIR = ETAPA2 / "data" / "processed"
PESOS = ETAPA3 / "modelos" / "resnet18_aug_seed0.pt"
CALIBRACION = ETAPA3 / "herramienta" / "calibracion.json"
SIZE = 64
TOP_K = 5
ALFA_OPACO = 250  # si toda la imagen es opaca, se toma como tinta oscura sobre fondo claro


class ResNet18Glifos(nn.Module):

    def __init__(self, n_classes, dropout=0.3):
        super().__init__()
        self.net = resnet18(weights=None)
        self.net.fc = nn.Sequential(nn.Dropout(dropout), nn.Linear(self.net.fc.in_features, n_classes))

    def forward(self, x):
        return self.net(x.expand(-1, 3, -1, -1))


def tinta_de_imagen(path):
    img = Image.open(path)
    rgba = np.array(img.convert("RGBA"))
    alfa = rgba[..., 3]
    if alfa.min() < ALFA_OPACO:
        return alfa, "alfa"
    gris = np.array(img.convert("L"))
    return (255 - gris).astype(np.uint8), "gris_invertido"


def cuadrado(tinta):
    rows = np.flatnonzero((tinta > INK_THRESHOLD).any(axis=1))
    cols = np.flatnonzero((tinta > INK_THRESHOLD).any(axis=0))
    if rows.size == 0:
        return None
    tinta = tinta[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    h, w = tinta.shape
    side = int(max(h, w) * (1 + 2 * MARGIN))
    canvas = np.zeros((side, side), dtype=np.uint8)
    top, left = (side - h) // 2, (side - w) // 2
    canvas[top:top + h, left:left + w] = tinta
    return canvas


def preprocesar(path):
    tinta, origen = tinta_de_imagen(path)
    sq = cuadrado(tinta)
    if sq is None:
        return None, origen, "la imagen no tiene trazo"
    if (sq > 128).mean() > MAX_INK_FRAC:
        return None, origen, "la imagen es una mancha rellena, no un trazo"
    x = np.array(Image.fromarray(sq).resize((SIZE, SIZE), Image.LANCZOS))
    return x, origen, None


def get_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def subclases_del_dataset():
    import csv
    with open(PROCESSED_DIR / "splits.csv") as f:
        return np.array(sorted({r["subclase"] for r in csv.DictReader(f)}))


def matriz_subclase_a_palabra(subclases):
    """Igual que common.subclass_to_word: meli_1 y meli_2 suman en meli."""
    palabra_de = [re.sub(r"_\d+$", "", s) for s in subclases]
    palabras = sorted(set(palabra_de))
    M = np.zeros((len(subclases), len(palabras)), dtype=np.float32)
    for i, w in enumerate(palabra_de):
        M[i, palabras.index(w)] = 1
    return M, np.array(palabras)


class ClasificadorGlifos:
    def __init__(self, pesos=PESOS, calibracion=CALIBRACION, device=None, requiere_calibracion=True):
        self.device = device or get_device()
        self.subclases = subclases_del_dataset()
        self.M, self.palabras = matriz_subclase_a_palabra(self.subclases)
        with open(PROCESSED_DIR / f"norm_stats{SIZE}.json") as f:
            stats = json.load(f)
        self.mean, self.std = stats["mean"], stats["std"]

        self.model = ResNet18Glifos(len(self.subclases))
        self.model.load_state_dict(torch.load(pesos, map_location="cpu"))
        self.model.eval().to(self.device)

        self.calibracion = None
        if Path(calibracion).exists():
            with open(calibracion) as f:
                self.calibracion = json.load(f)
        elif requiere_calibracion:
            raise FileNotFoundError(f"falta {calibracion}; corre primero Etapa_3/herramienta/calibrar.py")

    @torch.no_grad()
    def logits(self, X):
        x = torch.from_numpy(np.asarray(X)).float().div(255).unsqueeze(1)
        x = (x - self.mean) / self.std
        salida = [self.model(lote.to(self.device)).cpu() for lote in torch.split(x, 256)]
        return torch.cat(salida).numpy()

    def proba_palabras(self, logits, temperatura=1.0):
        z = logits / temperatura
        z = z - z.max(axis=1, keepdims=True)
        p = np.exp(z)
        p /= p.sum(axis=1, keepdims=True)
        return p @ self.M

    def estado(self, confianza):
        u = self.calibracion["umbrales"]
        if confianza >= u["aceptar"]:
            return "aceptada"
        if confianza >= u["rechazar"]:
            return "dudosa"
        return "rechazada"

    def clasificar(self, path):
        path = Path(path)
        resultado = {"imagen": path.name, "estado": "rechazada", "palabra": None, "confianza": None,
                     "candidatas": [], "motivo": None}
        if not path.is_file():
            resultado["motivo"] = "no existe el archivo"
            return resultado
        try:
            x, origen, motivo = preprocesar(path)
        except (OSError, ValueError) as e:
            resultado["motivo"] = f"no se pudo leer la imagen ({type(e).__name__})"
            return resultado
        resultado["origen_tinta"] = origen
        if x is None:
            resultado["motivo"] = motivo
            return resultado

        T = self.calibracion["temperatura"]
        p = self.proba_palabras(self.logits(x[None]), T)[0]
        orden = np.argsort(-p)[:TOP_K]
        conf = float(p[orden[0]])
        estado = self.estado(conf)
        resultado.update({
            "estado": estado,
            # si se rechaza no se entrega palabra, las candidatas quedan solo para el registro
            "palabra": None if estado == "rechazada" else str(self.palabras[orden[0]]),
            "confianza": round(conf, 4),
            "candidatas": [{"palabra": str(self.palabras[i]), "probabilidad": round(float(p[i]), 4)}
                           for i in orden],
            "motivo": {
                "aceptada": "confianza calibrada sobre el umbral de aceptación",
                "dudosa": "confianza entre los umbrales: revisar las candidatas",
                "rechazada": "confianza bajo el umbral de rechazo: el modelo no reconoce el glifo",
            }[estado],
        })
        return resultado


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    clf = ClasificadorGlifos()
    for ruta in sys.argv[1:]:
        print(json.dumps(clf.clasificar(ruta), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
