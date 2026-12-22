"""Estadísticas por partido desde la API pública de ESPN (sin clave).

Guarda por partido: remates, remates a puerta, córners, faltas, amarillas, rojas,
atajadas y posesión de cada equipo. Con eso arma promedios casa/fuera (últimos 10)
para los mercados de remates, remates a puerta, atajadas y faltas.

Uso:
  python -m src.espn                 # actualiza los últimos 4 días y recalcula promedios
  python -m src.espn desde=20260701  # recarga desde esa fecha (primera vez)
"""
from .datos import contar_tarjetas
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

SALIDA = os.path.join("docs", "data")
RUTA_PARTIDOS = os.path.join(SALIDA, "espn_partidos.json")
RUTA_STATS = os.path.join(SALIDA, "estadisticas_espn.json")
BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

# slug de ESPN -> nombre de liga del bot
LIGAS = {
    "eng.1": "Premier League", "eng.2": "Championship", "esp.1": "LaLiga", "ita.1": "Serie A",
    "ger.1": "Bundesliga", "fra.1": "Ligue 1", "ned.1": "Eredivisie", "por.1": "Portugal",
    "sco.1": "Escocia", "bel.1": "Bélgica", "tur.1": "Turquía", "col.1": "Colombia",
    "mex.1": "México", "bra.1": "Brasil", "arg.1": "Argentina", "usa.1": "MLS",
    "chi.1": "Chile", "ecu.1": "Ecuador", "per.1": "Perú", "uru.1": "Uruguay", "par.1": "Paraguay",
    "bol.1": "Bolivia", "bra.2": "Brasil Serie B",
    "ksa.1": "Arabia Saudita", "eng.3": "League One", "eng.4": "League Two", "fra.2": "Ligue 2",
    "sco.2": "Escocia Championship", "aus.1": "A-League", "den.1": "Dinamarca", "esp.2": "LaLiga 2",
    "ger.2": "2. Bundesliga", "gre.1": "Grecia", "ita.2": "Serie B", "jpn.1": "Japón J1",
    "ned.2": "Eerste Divisie", "rsa.1": "Sudáfrica",
    "conmebol.libertadores": "Libertadores", "conmebol.sudamericana": "Sudamericana",
    "uefa.champions": "Champions League", "uefa.europa": "Europa League", "uefa.europa.conf": "Conference League",
}
CAMPOS = {"totalShots": "remates", "shotsOnTarget": "a_puerta", "wonCorners": "corners", "foulsCommitted": "faltas",
          "yellowCards": "amarillas", "redCards": "rojas", "saves": "atajadas", "possessionPct": "posesion"}
N_ULTIMOS = 10
COPAS = ("Champions League", "Europa League", "Conference League", "Libertadores", "Sudamericana")


def _get(url, intentos=3):
    for i in range(intentos):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (400, 404):
                return {}
        except Exception:  # noqa: BLE001
            pass
        time.sleep(2 * (i + 1))
    return {}


def _num(v):
    try:
        return float(str(v).replace("%", ""))
    except (TypeError, ValueError):
        return None


def _cargar(ruta, vacio):
    try:
        with open(ruta, encoding="utf-8") as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return vacio


def eventos(slug, desde, hasta):
    """Partidos terminados de una liga entre dos fechas (YYYYMMDD). ESPN ya no acepta rangos: va día por día."""
    from concurrent.futures import ThreadPoolExecutor
    ini = datetime.strptime(desde, "%Y%m%d")
    fin = datetime.strptime(hasta, "%Y%m%d")
    dias = [(ini + timedelta(days=i)).strftime("%Y%m%d") for i in range((fin - ini).days + 1)]
    with ThreadPoolExecutor(6) as ex:
        js = list(ex.map(lambda d: _get(f"{BASE}/{slug}/scoreboard?dates={d}", intentos=2), dias))
    res, vistos = [], set()
    for j in js:
        for ev in j.get("events", []):
            if ev.get("status", {}).get("type", {}).get("completed") and ev["id"] not in vistos:
                vistos.add(ev["id"])
                res.append(ev)
    return res


def valido(p):
    """Descarta partidos sin estadísticas reales (ESPN a veces pone todo en cero)."""
    rl, rv = p["local_stats"].get("remates"), p["visita_stats"].get("remates")
    return rl is not None and rv is not None and (rl + rv) > 0


def detalle(slug, ev):
    s = _get(f"{BASE}/{slug}/summary?event={ev['id']}")
    equipos = s.get("boxscore", {}).get("teams", [])
    comp = (ev.get("competitions") or [{}])[0]
    lado = {c["team"]["id"]: c.get("homeAway") for c in comp.get("competitors", [])}
    goles = {c.get("homeAway"): _num(c.get("score")) for c in comp.get("competitors", [])}
    out = {"id": ev["id"], "liga": LIGAS[slug], "slug": slug, "fecha": ev["date"][:10]}
    for t in equipos:
        ha = lado.get(t["team"]["id"])
        if ha not in ("home", "away"):
            continue
        st = {CAMPOS[x["name"]]: _num(x.get("displayValue")) for x in t.get("statistics", []) if x.get("name") in CAMPOS}
        clave = "local" if ha == "home" else "visita"
        out[clave] = t["team"]["displayName"]
        out[clave + "_stats"] = st
    out["goles"] = [goles.get("home"), goles.get("away")]
    if "local" not in out or "visita" not in out:
        return None
    return out if valido(out) else None  # partido sin estadísticas (pasa en ligas chicas)


def actualizar(desde=None):
    datos = _cargar(RUTA_PARTIDOS, {"partidos": {}})
    hoy = datetime.now(timezone(timedelta(hours=-5)))
    desde = desde or (hoy - timedelta(days=4)).strftime("%Y%m%d")
    hasta = hoy.strftime("%Y%m%d")
    nuevos = 0
    for slug in LIGAS:
        evs = eventos(slug, desde, hasta)
        faltan = [ev for ev in evs if ev["id"] not in datos["partidos"]]
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(6) as ex:
            for ev, d in zip(faltan, ex.map(lambda e: detalle(slug, e), faltan)):
                if d:
                    datos["partidos"][ev["id"]] = d
                    nuevos += 1
        print(f"  espn {slug}: {len(evs)} terminados, total guardados {sum(1 for p in datos['partidos'].values() if p['slug'] == slug)}")
    datos["actualizado"] = hoy.isoformat(timespec="minutes")
    with open(RUTA_PARTIDOS, "w", encoding="utf-8") as fh:
        json.dump(datos, fh, ensure_ascii=False)
    print(f"ESPN: {nuevos} partidos nuevos")
    return datos


def promedios(datos):
    """Promedios casa/fuera de los últimos N partidos de liga de cada equipo: a favor y en contra."""
    por_equipo = {}
    for p in sorted(datos["partidos"].values(), key=lambda x: x["fecha"]):
        if not valido(p):
            continue  # las copas quedan como su propia "liga" (Champions League, etc.): no se mezclan con la liga local
        for yo, rival, cond in (("local", "visita", "casa"), ("visita", "local", "fuera")):
            clave = (p["liga"], p[yo])
            fila = {"fecha": p["fecha"]}
            for c in ("remates", "a_puerta", "corners", "faltas", "amarillas", "rojas", "atajadas", "posesion"):
                fila[c] = p[yo + "_stats"].get(c)
                fila[c + "_contra"] = p[rival + "_stats"].get(c)
            g = p.get("goles") or [None, None]
            fila["goles"], fila["goles_contra"] = (g[0], g[1]) if yo == "local" else (g[1], g[0])
            por_equipo.setdefault(clave, {"casa": [], "fuera": []})[cond].append(fila)
    salida = {}
    for (liga, eq), conds in por_equipo.items():
        e = {}
        if liga in COPAS:  # en copas hay pocos partidos por condición: también el total sin separar casa/fuera
            conds = dict(conds, todos=sorted(conds["casa"] + conds["fuera"], key=lambda f: f["fecha"]))
        for cond, filas in conds.items():
            ult = filas[-N_ULTIMOS:]
            if not ult:
                continue
            prom = {"n": len(ult), "ultimo": ult[-1]["fecha"]}
            for c in ult[0]:
                if c == "fecha":
                    continue
                vals = [f[c] for f in ult if f.get(c) is not None]
                prom[c] = round(sum(vals) / len(vals), 2) if vals else None
            e[cond] = prom
        salida.setdefault(liga, {})[eq] = e
    with open(RUTA_STATS, "w", encoding="utf-8") as fh:
        json.dump({"actualizado": datos.get("actualizado"), "fuente": "ESPN (Opta/Stats Perform)", "n_ultimos": N_ULTIMOS,
                   "nota": "Promedio de los últimos 10 partidos de liga en casa y fuera. Remates = totalShots de ESPN.",
                   "equipos": salida}, fh, ensure_ascii=False, indent=1)
    print(f"ESPN: promedios de {sum(len(v) for v in salida.values())} equipos en {len(salida)} ligas")


if __name__ == "__main__":
    arg = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    d = actualizar(arg.get("desde"))
    promedios(d)


CONVERTIR = {"remates": "tiros", "a_puerta": "tiros_puerta", "corners": "corners", "faltas": "faltas",
             "atajadas": "atajadas", "goles": "goles"}


def _a_formato_bot(prom):
    """Pasa un bloque casa/fuera de ESPN al formato de estadisticas.json (tiros, tiros_puerta, tarjetas...)."""
    out = {"n": prom.get("n", 0)}
    for a, b in CONVERTIR.items():
        out[b], out[b + "_contra"] = prom.get(a), prom.get(a + "_contra")
    for suf in ("", "_contra"):
        am, ro = prom.get("amarillas" + suf), prom.get("rojas" + suf)
        out["tarjetas" + suf] = round(contar_tarjetas(am, ro), 2) if am is not None else None
    return out


def complementar(est_eq, ruta=RUTA_STATS):
    """Completa las ligas sin tiros/córners/tarjetas (Colombia, Brasil, Argentina, México, MLS) con ESPN.
    Las ligas que ya traen esos datos de football-data.co.uk no se tocan."""
    try:
        with open(ruta, encoding="utf-8") as fh:
            espn = json.load(fh).get("equipos", {})
    except Exception:  # noqa: BLE001
        return est_eq, []
    usadas = []
    for liga, equipos in espn.items():
        actual = est_eq.get(liga, {})
        con_datos = any((v.get("casa") or {}).get("tiros") is not None for v in actual.values())
        if con_datos:
            continue
        est_eq[liga] = {eq: {c: _a_formato_bot(e[c]) for c in ("casa", "fuera", "todos") if c in e}
                        for eq, e in equipos.items()}
        for v in est_eq[liga].values():
            v.setdefault("casa", {"n": 0})
            v.setdefault("fuera", {"n": 0})
        usadas.append(liga)
    if usadas:
        print("  estadísticas ESPN añadidas para:", ", ".join(usadas))
    return est_eq, usadas


def faltantes_en_betplay(lista_betplay, fecha):
    """Partidos de ESPN (ligas que seguimos) del día `fecha` (YYYYMMDD) que no aparecen en la lista de BetPlay."""
    from concurrent.futures import ThreadPoolExecutor
    from .oddspapi import parecido
    def uno(slug):
        j = _get(f"{BASE}/{slug}/scoreboard?dates={fecha}", intentos=1)
        return [(LIGAS[slug], c["competitions"][0]["competitors"]) for c in j.get("events", [])
                if (c.get("status", {}).get("type", {}).get("state") == "pre")]  # solo los que aún no empiezan
    with ThreadPoolExecutor(6) as ex:
        res = [x for xs in ex.map(uno, list(LIGAS)) for x in xs]
    faltan = []
    for liga, comp in res:
        try:
            loc = next(c["team"]["displayName"] for c in comp if c.get("homeAway") == "home")
            vis = next(c["team"]["displayName"] for c in comp if c.get("homeAway") == "away")
        except StopIteration:
            continue
        if not any(min(parecido(loc, b.get("local") or ""), parecido(vis, b.get("visita") or "")) >= 0.6 for b in lista_betplay):
            faltan.append(f"{liga}: {loc} vs {vis}")
    return faltan
