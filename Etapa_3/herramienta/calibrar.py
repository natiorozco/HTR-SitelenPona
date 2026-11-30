"""Calibración de la herramienta (ajustada solo con validación)

primero revisa que la herramienta da lo mismo que la Etapa 2, después busca la temperatura que minimiza la NLL en validación y
elige dos umbrales: aceptar es el más bajo con a lo más 1 % de error entre las aceptadas, y rechazar es el percentil 1 de la confianza. 
Test solo se usa para reportar. 
Guarda herramienta/calibracion.json, resultados/calibracion.md y las figuras.

    python Etapa_3/herramienta/calibrar.py
"""

import hashlib
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clasificador import CALIBRACION, ETAPA2, ETAPA3, PESOS, SIZE, ClasificadorGlifos, preprocesar  # noqa: E402

sys.path.insert(0, str(ETAPA2))
from common import load_data  # noqa: E402

RIESGO_MAX = 0.01
PERCENTIL_RECHAZO = 1.0
N_BINS_ECE = 15
N_VERIFICAR_PNG = 300
SEED = 0
RESULTADOS = ETAPA3 / "resultados"
FIGURAS = RESULTADOS / "figuras"
RAW_DIR = ETAPA2 / "sitelen-pona-handwritten-png-samples"
PREDS_ETAPA2 = ETAPA2 / "results" / "preds" / "resnet18_aug_seed0.csv"

AZUL, NARANJA = "#2a78d6", "#eb6834"
TINTA, TINTA_2, MUTED, GRID = "#0b0b0b", "#52514e", "#898781", "#e1e0d9"


def verificar_png(ids, X_npz, rng):
    elegidos = rng.choice(len(ids), size=min(N_VERIFICAR_PNG, len(ids)), replace=False)
    iguales, max_dif = 0, 0
    for i in elegidos:
        x, _, motivo = preprocesar(RAW_DIR / f"{ids[i]}.png")
        assert motivo is None, f"{ids[i]} quedó rechazada por calidad y está en el dataset"
        dif = int(np.abs(x.astype(int) - X_npz[i].astype(int)).max())
        iguales += dif == 0
        max_dif = max(max_dif, dif)
    return {"revisadas": len(elegidos), "identicas": int(iguales), "max_diferencia_pixel": max_dif}


def verificar_preds(ids_test, pred_test):
    import csv
    with open(PREDS_ETAPA2) as f:
        ref = {r["id"]: r["y_pred"] for r in csv.DictReader(f) if r["split"] == "test"}
    coincide = np.mean([ref[i] == p for i, p in zip(ids_test, pred_test)])
    return {"muestras": len(ids_test), "coincidencia_top1": float(coincide)}


def nll(p_palabras, y):
    return float(-np.log(np.clip(p_palabras[np.arange(len(y)), y], 1e-12, None)).mean())


def ajustar_temperatura(clf, logits, y):
    grid = np.exp(np.linspace(np.log(0.25), np.log(10), 400))
    perdidas = [nll(clf.proba_palabras(logits, t), y) for t in grid]
    return float(grid[int(np.argmin(perdidas))])


def ece(conf, acierto, n_bins=N_BINS_ECE):
    bordes = np.linspace(0, 1, n_bins + 1)
    total = 0.0
    for lo, hi in zip(bordes[:-1], bordes[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            total += m.mean() * abs(acierto[m].mean() - conf[m].mean())
    return float(total)


def elegir_umbrales(conf, acierto):
    orden = np.argsort(-conf)
    conf_o, ok_o = conf[orden], acierto[orden]
    riesgo = 1 - np.cumsum(ok_o) / np.arange(1, len(ok_o) + 1)
    validos = np.flatnonzero(riesgo <= RIESGO_MAX)
    aceptar = float(conf_o[validos.max()])
    rechazar = float(np.percentile(conf, PERCENTIL_RECHAZO))
    assert rechazar < aceptar, "el umbral de rechazo quedó sobre el de aceptación"
    return {"aceptar": round(aceptar, 4), "rechazar": round(rechazar, 4)}


def reparto(clf, conf, acierto):
    estados = np.array([clf.estado(c) for c in conf])
    filas = {}
    for e in ("aceptada", "dudosa", "rechazada"):
        m = estados == e
        filas[e] = {"fraccion": float(m.mean()), "n": int(m.sum()),
                    "exactitud": float(acierto[m].mean()) if m.any() else None}
    # errores que pasan como aceptada: el agente los diría sin avisar
    filas["errores_aceptados"] = {"n": int(((estados == "aceptada") & ~acierto).sum()),
                                  "fraccion_de_errores": float(((estados == "aceptada") & ~acierto).sum()
                                                               / max(1, (~acierto).sum()))}
    return filas


def estilo(ax):
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(MUTED)
    ax.tick_params(colors=TINTA_2, labelsize=8)
    ax.grid(color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def figura_confiabilidad(conf_antes, conf_despues, acierto, T, path):
    bordes = np.linspace(0, 1, N_BINS_ECE + 1)
    centros = (bordes[:-1] + bordes[1:]) / 2
    fig, ax = plt.subplots(figsize=(4.2, 3.8))
    estilo(ax)
    ax.plot([0, 1], [0, 1], color=MUTED, linewidth=1, linestyle="--", label="calibración perfecta")
    for conf, color, nombre in ((conf_antes, NARANJA, "sin calibrar (T = 1)"),
                                (conf_despues, AZUL, f"temperature scaling (T = {T:.2f})")):
        xs, ys = [], []
        for c, lo, hi in zip(centros, bordes[:-1], bordes[1:]):
            m = (conf > lo) & (conf <= hi)
            if m.sum() >= 5:
                xs.append(conf[m].mean())
                ys.append(acierto[m].mean())
        ax.plot(xs, ys, color=color, linewidth=2, marker="o", markersize=4, label=nombre)
    ax.set_xlabel("confianza media del bin", color=TINTA_2, fontsize=9)
    ax.set_ylabel("exactitud del bin", color=TINTA_2, fontsize=9)
    ax.set_title("Confiabilidad en test (T ajustada en validación)", fontsize=10, color=TINTA, loc="left")
    ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def figura_riesgo_cobertura(conf, acierto, umbrales, path):
    orden = np.argsort(-conf)
    ok_o = acierto[orden]
    n = np.arange(1, len(ok_o) + 1)
    cobertura, riesgo = n / len(ok_o), 1 - np.cumsum(ok_o) / n
    fig, ax = plt.subplots(figsize=(4.8, 3.6))
    estilo(ax)
    ax.plot(cobertura, riesgo * 100, color=AZUL, linewidth=2)
    for nombre, t in (("aceptar", umbrales["aceptar"]), ("rechazar", umbrales["rechazar"])):
        cob = (conf >= t).mean()
        r = 100 * (1 - acierto[conf >= t].mean())
        ax.plot([cob], [r], marker="o", markersize=8, color=AZUL, markeredgecolor="white",
                markeredgewidth=2)
        ax.annotate(f"umbral {nombre} ({t:.2f})\ncobertura {cob:.1%}, riesgo {r:.2f} %", (cob, r),
                    textcoords="offset points", xytext=(-150, 12 if nombre == "aceptar" else 22),
                    fontsize=7.5, color=TINTA_2,
                    arrowprops={"arrowstyle": "-", "color": MUTED, "linewidth": 0.8})
    ax.set_xlabel("cobertura (fracción de glifos con confianza ≥ umbral)", color=TINTA_2, fontsize=8.5)
    ax.set_ylabel("riesgo selectivo (% de error)", color=TINTA_2, fontsize=9)
    ax.set_title("Riesgo frente a cobertura en test", fontsize=10, color=TINTA, loc="left")
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def main():
    rng = np.random.default_rng(SEED)
    clf = ClasificadorGlifos(requiere_calibracion=False)
    X, meta = load_data(SIZE)
    palabra_idx = {w: i for i, w in enumerate(clf.palabras)}
    y = np.array([palabra_idx[c] for c in meta["clase"]])
    val, test = meta["split"] == "val", meta["split"] == "test"

    print("verificando el preprocesamiento contra glifos64.npz...")
    chequeo_png = verificar_png(meta["id"][val | test], X[val | test], rng)
    print(f"  {chequeo_png}")

    logits_val, logits_test = clf.logits(X[val]), clf.logits(X[test])
    p_val_1, p_test_1 = clf.proba_palabras(logits_val), clf.proba_palabras(logits_test)
    chequeo_preds = verificar_preds(meta["id"][test], clf.palabras[p_test_1.argmax(1)])
    print(f"  predicciones contra la Etapa 2: {chequeo_preds}")

    T = ajustar_temperatura(clf, logits_val, y[val])
    p_val, p_test = clf.proba_palabras(logits_val, T), clf.proba_palabras(logits_test, T)
    ok_val, ok_test = p_val.argmax(1) == y[val], p_test.argmax(1) == y[test]
    conf_val, conf_test = p_val.max(1), p_test.max(1)
    umbrales = elegir_umbrales(conf_val, ok_val)
    clf.calibracion = {"temperatura": T, "umbrales": umbrales}

    metricas = {}
    for nombre, p1, p, ok, yy in (("val", p_val_1, p_val, ok_val, y[val]),
                                  ("test", p_test_1, p_test, ok_test, y[test])):
        metricas[nombre] = {
            "exactitud_top1": float(ok.mean()),
            "nll_antes": nll(p1, yy), "nll_despues": nll(p, yy),
            "ece_antes": ece(p1.max(1), p1.argmax(1) == yy), "ece_despues": ece(p.max(1), ok),
            "reparto": reparto(clf, p.max(1), ok),
        }

    with open(PESOS, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    salida = {
        "temperatura": round(T, 4),
        "umbrales": umbrales,
        "criterios": {"riesgo_max_aceptadas_val": RIESGO_MAX,
                      "percentil_rechazo_val": PERCENTIL_RECHAZO,
                      "ajuste": "solo validación; test solo se reporta"},
        "pesos": {"archivo": PESOS.name, "sha256": sha},
        "verificacion": {"preprocesamiento_png": chequeo_png, "predicciones_etapa2": chequeo_preds},
        "metricas": metricas,
    }
    with open(CALIBRACION, "w") as f:
        json.dump(salida, f, indent=2, ensure_ascii=False)

    FIGURAS.mkdir(parents=True, exist_ok=True)
    figura_confiabilidad(p_test_1.max(1), conf_test, ok_test, T, FIGURAS / "confiabilidad_test.png")
    figura_riesgo_cobertura(conf_test, ok_test, umbrales, FIGURAS / "riesgo_cobertura_test.png")
    escribir_md(salida)
    print(json.dumps({k: salida[k] for k in ("temperatura", "umbrales")}, indent=2))
    print(f"-> {CALIBRACION}\n-> {RESULTADOS / 'calibracion.md'}\n-> {FIGURAS}")


def escribir_md(s):
    pct = lambda v: "—" if v is None else f"{100 * v:.2f} %"
    lineas = [
        "# Calibración de la herramienta (ResNet18 aug, semilla 0)",
        "",
        f"Temperatura ajustada en validación: **T = {s['temperatura']:.2f}**. "
        f"Umbrales sobre la confianza calibrada: aceptar ≥ **{s['umbrales']['aceptar']:.4f}** "
        f"(riesgo ≤ {100 * RIESGO_MAX:.0f} % entre las aceptadas en validación), "
        f"rechazar < **{s['umbrales']['rechazar']:.4f}** (percentil {PERCENTIL_RECHAZO:.0f} de la "
        "confianza en validación).",
        "",
        "| Partición | Top-1 | NLL antes → después | ECE antes → después |",
        "|---|---|---|---|",
    ]
    for k, m in s["metricas"].items():
        lineas.append(f"| {k} | {pct(m['exactitud_top1'])} | {m['nll_antes']:.3f} → {m['nll_despues']:.3f} "
                      f"| {pct(m['ece_antes'])} → {pct(m['ece_despues'])} |")
    lineas += ["", "Reparto por estado (exactitud del top-1 dentro de cada estado):", "",
               "| Partición | Aceptada | Dudosa | Rechazada | Errores que pasan como aceptada |",
               "|---|---|---|---|---|"]
    for k, m in s["metricas"].items():
        r = m["reparto"]
        celda = lambda e: f"{pct(r[e]['fraccion'])} (exactitud {pct(r[e]['exactitud'])})"
        lineas.append(f"| {k} | {celda('aceptada')} | {celda('dudosa')} | {celda('rechazada')} "
                      f"| {r['errores_aceptados']['n']} ({pct(r['errores_aceptados']['fraccion_de_errores'])} "
                      "de los errores) |")
    v = s["verificacion"]
    lineas += ["", "Verificación del pipeline:", "",
               f"- Preprocesamiento desde el PNG: {v['preprocesamiento_png']['identicas']} de "
               f"{v['preprocesamiento_png']['revisadas']} imágenes idénticas a `glifos64.npz` "
               f"(diferencia máxima {v['preprocesamiento_png']['max_diferencia_pixel']}).",
               f"- Top-1 en test igual a `resnet18_aug_seed0.csv` de la Etapa 2 en "
               f"{pct(v['predicciones_etapa2']['coincidencia_top1'])} de "
               f"{v['predicciones_etapa2']['muestras']} glifos.",
               "", "Figuras: `figuras/confiabilidad_test.png`, `figuras/riesgo_cobertura_test.png`."]
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    (RESULTADOS / "calibracion.md").write_text("\n".join(lineas) + "\n")


if __name__ == "__main__":
    main()
