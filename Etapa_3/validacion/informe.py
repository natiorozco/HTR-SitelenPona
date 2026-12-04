"""Resume cobertura, riesgo y fidelidad a partir de las observaciones."""
from collections import defaultdict


def tasa(n, d):
    return n / d if d else None


def metricas(filas, sesiones, sistema):
    n = len(filas)
    con_etiqueta = [f for f in filas if f["etiqueta"] is not None]
    estados = [f[f"estado_{sistema}"] for f in filas]
    aceptadas = [f for f in filas if f[f"estado_{sistema}"] == "aceptada"]
    errores = sum(f["etiqueta"] != f[f"palabra_{sistema}"] for f in aceptadas)
    aceptadas_etiquetadas = [f for f in aceptadas if f["etiqueta"] is not None]
    concordancia = sum(f["estado_agente"] == f["estado_resnet"]
                       and f["palabra_agente"] == f["palabra_resnet"] for f in filas)
    entregadas = sum(e in ("aceptada", "dudosa", "rechazada") for e in estados)
    es_agente = sistema == "agente"
    return {
        "sistema": sistema, "n": n, "etiquetadas": len(con_etiqueta),
        "aceptadas": len(aceptadas), "dudosas": estados.count("dudosa"),
        "rechazadas": estados.count("rechazada"), "sin_entrega": estados.count("sin_entrega"),
        "cobertura": tasa(len(aceptadas), n), "errores_aceptados": errores,
        "riesgo": tasa(errores, len(aceptadas)),
        "exactitud_aceptadas_etiquetadas": tasa(
            sum(f[f"palabra_{sistema}"] == f["etiqueta"] for f in aceptadas_etiquetadas),
            len(aceptadas_etiquetadas)),
        "tasa_rechazo_ood": tasa(estados.count("rechazada"), n)
        if filas[0]["escenario"] == "fuera_dominio" else None,
        "concordancia_exacta": tasa(concordancia, entregadas) if es_agente else None,
        "concordancias": concordancia if es_agente else None,
        "glifos_con_llamada": sum(f["clasificada_por_agente"] for f in filas) if es_agente else None,
        "sesiones": len(sesiones) if es_agente else None,
        "sesiones_entregadas": sum(s["motivo"] == "entregada" for s in sesiones) if es_agente else None,
        "intentos_entrega": sum(s["intentos"] for s in sesiones) if es_agente else None,
        "intervenciones": sum(s["intervenciones"] for s in sesiones) if es_agente else None,
        "sesiones_con_intervencion": sum(s["intervenciones"] > 0 for s in sesiones) if es_agente else None,
        "sesiones_corregidas": sum(s["intervenciones"] > 0 and s["motivo"] == "entregada"
                                   for s in sesiones) if es_agente else None,
    }


def resumir(filas, sesiones):
    grupos = defaultdict(list)
    for fila in filas:
        escenario, variante = fila["escenario"], fila["variante"]
        grupos[escenario, "todas"].append(fila)
        grupos[escenario, variante].append(fila)
    sesiones_grupo = defaultdict(list)
    for sesion in sesiones:
        escenario, variante = sesion["escenario"], sesion["variante"]
        sesiones_grupo[escenario, "todas"].append(sesion)
        sesiones_grupo[escenario, variante].append(sesion)
    sistemas = ("resnet", "agente") if sesiones else ("resnet",)
    return [
        {"escenario": e, "variante": v, **metricas(grupos[e, v], sesiones_grupo[e, v], sistema)}
        for e, v in sorted(grupos, key=lambda k: (k[0], k[1] != "todas", k[1]))
        for sistema in sistemas
    ]


def porcentaje(valor):
    return "—" if valor is None else f"{100 * valor:.1f} %"


def escribir_informe(salida, resumen, filas, sesiones, config):
    agente = config["modo"] == "agente"
    lineas = [
        "# Validación del agente" if agente else "# Diagnóstico de ResNet18",
        "",
        f"Se evaluaron {len(filas)} entradas con semilla de muestreo {config['seed_muestreo']}.",
        "",
        "| Escenario | Variante | Sistema | N | Aceptadas | Dudosas | Rechazadas | Sin entrega | "
        "Cobertura | Errores aceptados | Riesgo | Exactitud sobre aceptadas etiquetadas |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in resumen:
        lineas.append(
            f"| {r['escenario']} | {r['variante']} | {r['sistema']} | {r['n']} | {r['aceptadas']} | "
            f"{r['dudosas']} | {r['rechazadas']} | {r['sin_entrega'] if agente and r['sistema'] == 'agente' else '—'} | "
            f"{porcentaje(r['cobertura'])} | {r['errores_aceptados']} | {porcentaje(r['riesgo'])} | "
            f"{porcentaje(r['exactitud_aceptadas_etiquetadas'])} |"
        )
    lineas += [
        "",
        "La cobertura cuenta solo las aceptadas sobre el total. El riesgo divide los errores aceptados "
        "por las aceptadas. Aceptar una palabra para una entrada fuera de dominio cuenta como error. "
        "La exactitud se calcula entre las aceptadas con etiqueta. El símbolo — indica que la medida "
        "carece de denominador o no aplica. Las dudosas pueden incluir una candidata.",
    ]
    if agente:
        lineas += [
            "", "## Fidelidad y verificador", "",
            "| Escenario | Concordancia exacta | Glifos con llamada | Entregas / sesiones | "
            "Intervenciones / intentos | Sesiones corregidas |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for r in resumen:
            if r["sistema"] != "agente" or r["variante"] != "todas":
                continue
            lineas.append(
                f"| {r['escenario']} | {porcentaje(r['concordancia_exacta'])} | "
                f"{r['glifos_con_llamada']}/{r['n']} | {r['sesiones_entregadas']}/{r['sesiones']} | "
                f"{r['intervenciones']}/{r['intentos_entrega']} | {r['sesiones_corregidas']} |"
            )
        lineas += [
            "", "La concordancia compara estado y palabra de los glifos entregados. Una intervención "
            "es un intento fallido de entregar una respuesta. Una sesión corregida tuvo al menos "
            "un intento fallido y acabó con una entrega válida. El verificador comprueba el contenido "
            "estructurado de cada glifo. El texto libre del mensaje queda en el registro.",
            "", "## Ejemplos rastreables", "",
        ]
    else:
        lineas += ["", "Esta corrida mide solo el clasificador calibrado.", "", "## Ejemplos", ""]
    sistema = "agente" if agente else "resnet"
    for escenario in sorted({f["escenario"] for f in filas}):
        candidatos = [f for f in filas if f["escenario"] == escenario]
        ejemplo = next((f for f in candidatos if f[f"estado_{sistema}"] == "aceptada"
                        and f[f"palabra_{sistema}"] != f["etiqueta"]), candidatos[0])
        anotar(lineas, ejemplo, sistema)
    a7 = [f for f in filas if f["origen"] == "A7"]
    for caso in a7:
        anotar(lineas, caso, sistema)
    if not config["fotos"]:
        lineas += ["", "La corrida queda pendiente de fotos de glifos manuscritos en papel."]
    if not config["a7_original"]:
        lineas += ["", "A7 corresponde a una recreación tipográfica. Su resultado caracteriza esta imagen específica."]
    if sesiones:
        lineas += ["", "Los JSONL de cada sesión se enlazan en [sesiones.csv](sesiones.csv)."]
    (salida / "informe.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def anotar(lineas, fila, sistema):
    etiqueta = fila["etiqueta"] or "sin palabra esperada"
    detalle = (f"- {fila['escenario']}/{fila['variante']}, `{fila['archivo']}` "
               f"({fila['origen']}). Etiqueta {etiqueta}. ResNet dio {fila['estado_resnet']}, "
               f"{fila['palabra_resnet'] or 'sin palabra'}, confianza {fila['confianza']}.")
    if sistema == "agente":
        detalle += (f" El agente dio {fila['estado_agente']}, {fila['palabra_agente'] or 'sin palabra'}. "
                    f"[Registro, posición {fila['posicion']}]({fila['registro']})")
    lineas.append(detalle)
