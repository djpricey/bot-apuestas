"""Cuota de cierre de cada pick publicado (fase 2 del plan de mejoras).

El analista escribe los picks del día en docs/data/picks_entrada/AAAA-MM-DD.json (una lista o {"picks": [...]},
ver FORMATO abajo). NO edita picks_registro.json: este script lo arma solo (así no hay choques de git entre
la corrida nocturna y este flujo que corre cada 30 minutos).
Este script corre cada 30 minutos (cierre.yml) y, para los picks que empiezan en menos de 90 minutos,
lee la cuota actual de BetPlay. La última foto antes del inicio queda como cuota de cierre.

Indicadores por pick:
  clv      = cuota_publicada / cuota_cierre - 1      (>0: tomamos mejor precio que el cierre)
  ev_cierre = cuota_publicada * prob_cierre - 1       (el que importa: valor contra el precio sin margen del cierre)

FORMATO de cada pick en picks_registro.json ("picks": [...]):
  {"id": "1223-braga-cor-u115", "fecha": "2026-12-23", "inicio": "2026-12-23T13:45-05:00",
   "partido": "SC Braga vs Académico Viseu", "local": "S.C. Braga", "visita": "Académico Viseu",
   "betplay_id": 1028239210,            # si se conoce (está en hoy.json -> betplay.id); si no, se busca por nombre
   "grupo": "con_ventaja" | "del_dia" | "escalon" | "seguimiento" | "sonadora",
   "mercado_en": "Total Corners",       # criterion.englishLabel de Kambi
   "tipo": "OT_UNDER",                  # outcome.type de Kambi (OT_OVER, OT_UNDER, OT_ONE, OT_CROSS, OT_TWO, OT_YES, OT_NO...)
   "linea": 11.5,                       # null si no aplica
   "seleccion": "Menos de 11.5 córners",
   "cuota_publicada": 1.38, "prob_publicada": 0.72, "publicado": "2026-12-23T01:30-05:00"}
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

from . import kambi

RUTA = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "picks_registro.json")
DIR_ENTRADA = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "picks_entrada")
RUTA_RES = os.path.join(os.path.dirname(__file__), "..", "docs", "data", "clv_resumen.json")
COL = timezone(timedelta(hours=-5))
VENTANA_MIN = 360  # el cron de GitHub corre cada 4-5 h en vez de cada 30 min: con 90 min casi nunca había foto (24-dic)


def _cargar():
    try:
        with open(RUTA, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {"picks": []}


def _inicio(p):
    try:
        return datetime.fromisoformat(p["inicio"])
    except (KeyError, ValueError, TypeError):
        return None


def _buscar_id(p, lista):
    from .oddspapi import parecido
    mejor, punt = None, 0
    for e in lista:
        if not e.get("local"):
            continue
        s = min(parecido(p.get("local") or p["partido"].split(" vs ")[0], e["local"]),
                parecido(p.get("visita") or p["partido"].split(" vs ")[-1], e["visita"]))
        if s > punt:
            mejor, punt = e, s
    return mejor["id"] if mejor and punt >= 0.72 else None


def foto(p):
    """Cuota actual y probabilidad sin margen (con su pareja de línea) de la selección del pick."""
    d = kambi._get(f"/betoffer/event/{p['betplay_id']}.json")
    for bo in d.get("betOffers", []):
        crit = (bo.get("criterion", {}).get("englishLabel") or "").strip()
        if crit.lower() != (p.get("mercado_en") or "").strip().lower():
            continue
        outs = [o for o in bo.get("outcomes", []) if o.get("odds")]
        linea = p.get("linea")
        if linea is not None:
            outs = [o for o in outs if o.get("line") is not None and abs(o["line"] / 1000 - float(linea)) < 1e-6]
        sel = [o for o in outs if o.get("type") == p.get("tipo")]
        if not sel:
            continue
        cuota = sel[0]["odds"] / 1000
        inv = sum(1000 / o["odds"] for o in outs)
        prob = (1000 / sel[0]["odds"]) / inv if len(outs) >= 2 else None
        return round(cuota, 3), (round(prob, 4) if prob else None)
    return None, None


def resumen(picks):
    """CLV medio por grupo y por tipo de mercado, con intervalo de confianza del 95 %."""
    import math
    grupos = {}
    for p in picks:
        if p.get("ev_cierre") is None:
            continue
        for k in (f"grupo:{p.get('grupo', '?')}", f"mercado:{p.get('mercado_en', '?')}", "todos"):
            grupos.setdefault(k, []).append(p)
    out = {}
    for k, ps in grupos.items():
        ev = [x["ev_cierre"] for x in ps]
        clv = [x["clv"] for x in ps if x.get("clv") is not None]
        n = len(ev)
        m = sum(ev) / n
        sd = math.sqrt(sum((x - m) ** 2 for x in ev) / (n - 1)) if n > 1 else None
        ic = [round(m - 1.96 * sd / math.sqrt(n), 4), round(m + 1.96 * sd / math.sqrt(n), 4)] if sd else None
        out[k] = {"n": n, "ev_cierre_medio": round(m, 4), "ic95": ic,
                  "clv_medio": round(sum(clv) / len(clv), 4) if clv else None,
                  "a_favor": sum(1 for x in clv if x > 0.001), "igual": sum(1 for x in clv if abs(x) <= 0.001),
                  "en_contra": sum(1 for x in clv if x < -0.001)}
    return out


def ingresar(reg):
    """Suma al registro los picks nuevos de docs/data/picks_entrada/*.json (por id)."""
    import glob
    ya = {p.get("id") for p in reg.get("picks", [])}
    n = 0
    for f in sorted(glob.glob(os.path.join(DIR_ENTRADA, "*.json"))):
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError) as e:
            print("  cierre: archivo de entrada ilegible", f, repr(e)[:80])
            continue
        for p in (d.get("picks", []) if isinstance(d, dict) else d):
            if p.get("id") and p["id"] not in ya and p.get("cuota_publicada"):
                reg.setdefault("picks", []).append(p)
                ya.add(p["id"])
                n += 1
    return n


def main():
    reg = _cargar()
    nuevos = ingresar(reg)
    if nuevos:
        print(f"cierre: {nuevos} picks nuevos en el registro")
    ahora = datetime.now(COL)
    lista = None
    cambios = 0
    for p in reg.get("picks", []):
        ini = _inicio(p)
        if not ini or p.get("cerrado"):
            continue
        if ini <= ahora:  # ya empezó: la última foto queda como cierre
            if p.get("cuota_cierre"):
                p["cerrado"] = True
                c, pc = p["cuota_cierre"], p.get("prob_cierre")
                p["clv"] = round(p["cuota_publicada"] / c - 1, 4)
                p["ev_cierre"] = round(p["cuota_publicada"] * pc - 1, 4) if pc else None
                try:
                    hc = datetime.fromisoformat(p["hora_cierre"])
                    p["horas_antes_cierre"] = round((ini - hc).total_seconds() / 3600, 1)
                except (KeyError, TypeError, ValueError):
                    pass
                cambios += 1
            elif ini < ahora - timedelta(hours=3):
                p["cerrado"] = True
                p["nota_cierre"] = f"sin foto en las {VENTANA_MIN // 60} h previas al inicio (no cuenta en el CLV)"
                cambios += 1
            continue
        primera = not p.get("prob_mercado")
        if not primera and (ini - ahora) > timedelta(minutes=VENTANA_MIN):
            continue
        if not p.get("betplay_id"):
            if lista is None:
                lista = kambi.partidos_futbol()
            p["betplay_id"] = _buscar_id(p, lista)
            if not p["betplay_id"]:
                p["nota_cierre"] = "no se encontró el partido en BetPlay"
                continue
        try:
            c, pr = foto(p)
        except Exception as e:  # noqa: BLE001 - un pick que falla no tumba los demás
            print("  cierre:", p.get("id"), repr(e)[:120])
            continue
        if c is None:
            p["nota_cierre"] = "mercado o línea no encontrados en BetPlay"
            continue
        hora = ahora.isoformat(timespec="minutes")
        if primera:  # primera foto: precio de mercado (sin margen) cerca de la publicación
            p["prob_mercado"], p["cuota_primera_foto"], p["hora_primera_foto"] = pr, c, hora
        if (ini - ahora) <= timedelta(minutes=VENTANA_MIN):
            p["cuota_cierre"], p["prob_cierre"], p["hora_cierre"] = c, pr, hora
        cambios += 1
    reg["resumen"] = resumen(reg.get("picks", []))
    reg["actualizado"] = ahora.isoformat(timespec="minutes")
    with open(RUTA, "w", encoding="utf-8") as fh:
        json.dump(reg, fh, ensure_ascii=False, indent=1)
    with open(RUTA_RES, "w", encoding="utf-8") as fh:
        json.dump({"actualizado": reg["actualizado"], "resumen": reg["resumen"]}, fh, ensure_ascii=False, indent=1)
    print(f"cierre: {cambios} picks actualizados; {sum(1 for p in reg.get('picks', []) if p.get('cerrado'))} cerrados en total")


if __name__ == "__main__":
    sys.exit(main())
