"""Libro de apuestas FICTICIAS del bot: apuesta solo, se liquida solo y lleva su bankroll.

Nunca usa plata real. Sirve para medir si lo que el bot 'cree' que es valor
de verdad gana a la larga, y para que el usuario pueda copiar sus apuestas.
"""
import json
import os
from datetime import datetime

import pandas as pd

BANKROLL_INICIAL = 100.0  # unidades ficticias
MAX_STAKE = 3.0
MIN_STAKE = 0.5

# Estrategia "error de precio" (desde 1-dic-2026): apuesta de prueba cuando BetPlay paga
# más que la cuota justa de Pinnacle. No usa el modelo propio. Sirve de grupo de control
# frente a los picks del análisis diario.
ERR_VENTAJA_MIN = 0.05
ERR_VENTAJA_MAX = 0.25   # más que esto suele ser un dato malo (otro evento, Sub-21, línea mal leída)
ERR_CUOTA_MAX = 4.0
ERR_MAX_DIA = 5
ERR_STAKE = 1.0


def _cargar(ruta):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"bankroll_inicial": BANKROLL_INICIAL, "apuestas": []}


def _gana(sel, hg, ag, local, visita):
    if sel in ("Local", f"Gana {local}"):
        return hg > ag
    if sel in ("Visita", f"Gana {visita}"):
        return ag > hg
    if sel == "Empate":
        return hg == ag
    if sel.startswith("Más de 2.5"):
        return hg + ag >= 3
    if sel.startswith("Menos de 2.5"):
        return hg + ag <= 2
    return None


def _gana_clave(clave, hg, ag):
    """Liquida por la clave del detector de errores: (categoría, tipo Kambi, línea)."""
    cat, tipo, linea = clave
    t = hg + ag
    if cat == "1x2":
        return {"OT_ONE": hg > ag, "OT_CROSS": hg == ag, "OT_TWO": ag > hg}.get(tipo)
    if cat == "dc":
        return {"OT_ONE_OR_CROSS": hg >= ag, "OT_CROSS_OR_TWO": ag >= hg, "OT_ONE_OR_TWO": hg != ag}.get(tipo)
    if cat == "goles" and linea is not None:
        return {"OT_OVER": t > linea, "OT_UNDER": t < linea}.get(tipo)
    if cat == "btts":
        ambos = hg > 0 and ag > 0
        return {"OT_YES": ambos, "OT_NO": not ambos}.get(tipo)
    if cat in ("goles_l", "goles_v") and linea is not None:
        g = hg if cat == "goles_l" else ag
        return {"OT_OVER": g > linea, "OT_UNDER": g < linea}.get(tipo)
    if cat == "dnb":
        if hg == ag:
            return "nula"
        return {"OT_ONE": hg > ag, "OT_TWO": ag > hg}.get(tipo)
    return None


def liquidar(libro, resultados):
    for a in libro["apuestas"]:
        if a["estado"] != "pendiente":
            continue
        f = pd.Timestamp(a["fecha"])
        cerca = resultados[(resultados["liga"] == a["liga"]) & ((resultados["fecha"] - f).abs() <= pd.Timedelta(days=2))]
        m = cerca[(cerca["home"] == a["local"]) & (cerca["away"] == a["visita"])]
        invertido = False
        if m.empty:  # en selecciones a veces la fuente pone al local al revés (cancha neutral)
            m = cerca[(cerca["home"] == a["visita"]) & (cerca["away"] == a["local"])]
            invertido = not m.empty
        if m.empty:
            continue
        r = m.iloc[0]
        hg, ag = (float(r["ag"]), float(r["hg"])) if invertido else (float(r["hg"]), float(r["ag"]))
        if pd.isna(hg) or pd.isna(ag):
            continue
        g = _gana_clave(a["clave"], hg, ag) if a.get("clave") else _gana(a["seleccion"], hg, ag, a["local"], a["visita"])
        if g is None:
            continue
        a["resultado"] = f"{int(hg)}-{int(ag)}"
        if g == "nula":
            a["estado"], a["ganancia"] = "nula", 0.0
            continue
        a["estado"] = "ganada" if g else "perdida"
        a["ganancia"] = round(a["stake"] * (a["cuota"] - 1), 2) if g else -a["stake"]


RUTA_ESPN = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "espn_partidos.json")


def liquidar_espn(libro, ruta=RUTA_ESPN):
    """Segunda vuelta con ESPN (90 minutos, incluye copas): para lo que football-data no trae o no empareja
    (nombres de BetPlay distintos, copas, Champions). Empareja por nombre parecido y fecha ±1 día."""
    pend = [a for a in libro["apuestas"] if a["estado"] == "pendiente" and (a.get("inicio") or a["fecha"]) < datetime.now().isoformat()]
    if not pend:
        return 0
    try:
        with open(ruta, encoding="utf-8") as fh:
            P = list(json.load(fh).get("partidos", {}).values())
    except (OSError, ValueError):
        return 0
    from .oddspapi import parecido
    n = 0
    for a in pend:
        f = pd.Timestamp(a["fecha"])
        mejor, punt, inv = None, 0, False
        for x in P:
            try:
                if abs((pd.Timestamp(x["fecha"]) - f).days) > 1:
                    continue
            except (KeyError, ValueError):
                continue
            nl = a.get("betplay_nombre", "").split(" - ") if a.get("betplay_nombre") else [a["local"], a["visita"]]
            if len(nl) != 2:
                nl = [a["local"], a["visita"]]
            for loc, vis, invertido in ((nl[0], nl[1], False), (nl[1], nl[0], True)):
                sc = min(parecido(loc, x["local"]), parecido(vis, x["visita"]))
                sc = max(sc, min(parecido(a["local"], x["local"] if not invertido else x["visita"]),
                                 parecido(a["visita"], x["visita"] if not invertido else x["local"])))
                if sc > punt:
                    mejor, punt, inv = x, sc, invertido
        if not mejor or punt < 0.72:
            continue
        hg, ag = float(mejor["goles"][0]), float(mejor["goles"][1])
        if inv:
            hg, ag = ag, hg
        g = _gana_clave(a["clave"], hg, ag) if a.get("clave") else _gana(a["seleccion"], hg, ag, a["local"], a["visita"])
        if g is None:
            continue
        a["resultado"] = f"{int(hg)}-{int(ag)}"
        a["liquidada_con"] = "ESPN"
        if g == "nula":
            a["estado"], a["ganancia"] = "nula", 0.0
        else:
            a["estado"] = "ganada" if g else "perdida"
            a["ganancia"] = round(a["stake"] * (a["cuota"] - 1), 2) if g else -a["stake"]
        n += 1
    return n


def apostar(libro, partidos, ahora):
    ya = {a["id"] for a in libro["apuestas"]}
    nuevas = 0
    for p in partidos:
        inicio = p.get("inicio")
        if not inicio or datetime.fromisoformat(inicio) <= ahora:
            continue  # nunca apuesta un partido que ya empezó
        for v in p.get("valor", []):
            pid = f"{p['fecha']}|{p['liga']}|{p['local']}|{p['visita']}|{v['seleccion']}"
            if pid in ya:
                continue
            c, pr = float(v["cuota"]), float(v["prob"])
            kelly = (pr * c - 1) / (c - 1)
            stake = max(MIN_STAKE, min(MAX_STAKE, round(kelly / 4 * 100 * 2) / 2))
            libro["apuestas"].append({
                "id": pid, "fecha": p["fecha"], "inicio": inicio, "liga": p["liga"],
                "local": p["local"], "visita": p["visita"], "seleccion": v["seleccion"],
                "cuota": c, "prob": pr, "ev": v["ev"], "stake": stake,
                "estado": "pendiente", "resultado": "", "ganancia": 0.0,
                "creada": ahora.isoformat(timespec="minutes"),
            })
            ya.add(pid)
            nuevas += 1
    return nuevas


def apostar_errores(libro, errores, ahora):
    """Apuestas de prueba por error de precio (BetPlay > Pinnacle sin margen). Una por partido, máx. ERR_MAX_DIA por día."""
    ya = {a["id"] for a in libro["apuestas"]}
    por_dia = {}
    for a in libro["apuestas"]:
        if a.get("origen") == "error_precio":
            por_dia[a["fecha"]] = por_dia.get(a["fecha"], 0) + 1
    partidos_ya = {(a["fecha"], a["local"], a["visita"]) for a in libro["apuestas"] if a.get("origen") == "error_precio"}
    cand = [e for e in errores
            if e.get("clave") and e.get("local") and ERR_VENTAJA_MIN <= e["ventaja"] <= ERR_VENTAJA_MAX
            and e["cuota_betplay"] <= ERR_CUOTA_MAX and (e.get("inicio") or "") > ahora.isoformat(timespec="minutes")]
    nuevas = 0
    for e in sorted(cand, key=lambda x: -x["kelly"]):
        clave_p = (e["fecha"], e["local"], e["visita"])
        if clave_p in partidos_ya or por_dia.get(e["fecha"], 0) >= ERR_MAX_DIA:
            continue
        pid = f"{e['fecha']}|{e['liga']}|{e['local']}|{e['visita']}|ERR|{e['seleccion']}"
        if pid in ya:
            continue
        libro["apuestas"].append({
            "id": pid, "origen": "error_precio", "fecha": e["fecha"], "inicio": e["inicio"], "liga": e["liga"],
            "local": e["local"], "visita": e["visita"], "mercado": e["mercado"], "seleccion": e["seleccion"],
            "clave": e["clave"], "cuota": e["cuota_betplay"], "prob": e["prob_pinnacle"], "ev": e["ventaja"],
            "betplay_id": e.get("betplay_id"), "betplay_nombre": e.get("betplay_nombre"),
            "veredicto_detector": e.get("veredicto"), "stake": ERR_STAKE,
            "estado": "pendiente", "resultado": "", "ganancia": 0.0,
            "creada": ahora.isoformat(timespec="minutes"),
        })
        ya.add(pid)
        partidos_ya.add(clave_p)
        por_dia[e["fecha"]] = por_dia.get(e["fecha"], 0) + 1
        nuevas += 1
    return nuevas


def _resumen_de(apuestas):
    cerr = [a for a in apuestas if a["estado"] in ("ganada", "perdida")]
    gan = sum(a["ganancia"] for a in cerr)
    jug = sum(a["stake"] for a in cerr)
    return {"ganancia": round(gan, 2), "roi": round(gan / jug, 4) if jug else None, "cerradas": len(cerr),
            "ganadas": sum(1 for a in cerr if a["estado"] == "ganada"),
            "pendientes": sum(1 for a in apuestas if a["estado"] == "pendiente")}


def resumen(libro):
    cerr = [a for a in libro["apuestas"] if a["estado"] in ("ganada", "perdida")]
    gan = sum(a["ganancia"] for a in cerr)
    jug = sum(a["stake"] for a in cerr)
    return {
        "bankroll": round(libro["bankroll_inicial"] + gan, 2),
        "ganancia": round(gan, 2),
        "roi": round(gan / jug, 4) if jug else None,
        "cerradas": len(cerr),
        "ganadas": sum(1 for a in cerr if a["estado"] == "ganada"),
        "pendientes": sum(1 for a in libro["apuestas"] if a["estado"] == "pendiente"),
        "por_origen": {
            "modelo": _resumen_de([a for a in libro["apuestas"] if a.get("origen", "modelo") == "modelo"]),
            "error_precio": _resumen_de([a for a in libro["apuestas"] if a.get("origen") == "error_precio"]),
        },
    }


def correr(ruta, partidos, resultados, ahora, errores=None):
    libro = _cargar(ruta)
    liquidar(libro, resultados)
    n_espn = liquidar_espn(libro)
    if n_espn:
        print(f"Libro ficticio: {n_espn} apuestas liquidadas con ESPN")
    n = apostar(libro, partidos, ahora)
    n += apostar_errores(libro, errores or [], ahora)
    libro["resumen"] = resumen(libro)
    hace3 = (ahora - pd.Timedelta(days=3)).isoformat()
    viejas = [f"{a['fecha']} {a['local']} vs {a['visita']} ({a['seleccion']})" for a in libro["apuestas"]
              if a["estado"] == "pendiente" and (a.get("inicio") or a["fecha"]) < hace3]
    libro["resumen"]["alerta_sin_liquidar"] = viejas
    if viejas:
        print(f"  AVISO libro: {len(viejas)} apuestas llevan más de 3 días sin liquidar: " + "; ".join(viejas[:6]))
    libro["actualizado"] = ahora.isoformat(timespec="minutes")
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(libro, fh, ensure_ascii=False, indent=1)
    print(f"Libro ficticio: {n} apuestas nuevas; bankroll {libro['resumen']['bankroll']} u.")
