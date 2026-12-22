"""Candidatas para una soñadora larga: cuotas 1.25-1.60 con probabilidad sin margen de BetPlay y rachas ESPN en contexto."""
import json, sys, time
from datetime import datetime, timezone, timedelta
from . import kambi, oddspapi
from .datos import contar_tarjetas
from .probabilidad import quitar_margen, encoger_racha, prob_final, tres_numeros, tipo_mercado

desde = datetime.now(timezone.utc)
hasta = datetime.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else desde + timedelta(days=3)
P = sorted(json.load(open("docs/data/espn_partidos.json"))["partidos"].values(), key=lambda p: p["fecha"])
equipos = sorted({p["local"] for p in P} | {p["visita"] for p in P})

ALIAS = {"Inter": "Internazionale", "1. FC Köln": "FC Cologne"}
def espn_nombre(n):
    n = ALIAS.get(n, n)
    best = max(equipos, key=lambda e: oddspapi.parecido(n, e))
    return best if oddspapi.parecido(n, best) >= 0.72 else None

def hist(team, lado, n=8):
    out = []
    for p in P:
        if lado == "L" and p["local"] == team:
            out.append((p["goles"][0], p["goles"][1], p["local_stats"], p["visita_stats"]))
        if lado == "V" and p["visita"] == team:
            out.append((p["goles"][1], p["goles"][0], p["visita_stats"], p["local_stats"]))
    return out[-n:]

def liga_de(team):
    for p in reversed(P):
        if team in (p["local"], p["visita"]):
            return p["liga"]
    return None


_LIGA = {}
def tuplas_liga(liga):
    """Todos los partidos de la liga vistos desde el local (x[0] goles local) y desde el visitante."""
    if liga not in _LIGA:
        ps = [p for p in P if p["liga"] == liga][-400:]
        casa = [(p["goles"][0], p["goles"][1], p["local_stats"], p["visita_stats"]) for p in ps]
        fuera = [(p["goles"][1], p["goles"][0], p["visita_stats"], p["local_stats"]) for p in ps]
        _LIGA[liga] = (casa, fuera)
    return _LIGA[liga]


def tasa(h, f):
    v = [f(x) for x in h]
    v = [x for x in v if x is not None]
    return (sum(v), len(v)) if v else (0, 0)

lista = [e for e in kambi.partidos_futbol() if e.get("inicio") and desde.isoformat() < e["inicio"].replace("Z", "+00:00") < hasta.isoformat()]
lista = [e for e in lista if oddspapi.liga_de_betplay(e)]
print("PARTIDOS", len(lista))
filas = []
for e in lista:
    try:
        d = kambi._get(f"/betoffer/event/{e['id']}.json")
        ms = []
        for bo in d.get("betOffers", []):
            crit = bo.get("criterion", {})
            ops = [(o.get("englishLabel") or o.get("label"), o["odds"] / 1000, (o.get("line") or 0) / 1000 or None)
                   for o in bo.get("outcomes", []) if o.get("odds")]
            if ops:
                ms.append({"mercado": (crit.get("englishLabel") or crit.get("label") or "").strip(), "opciones": ops})
    except Exception:
        continue
    time.sleep(0.2)
    loc, vis = e["local"], e["visita"]
    el, ev = espn_nombre(loc), espn_nombre(vis)
    hl = hist(el, "L") if el else []
    hv = hist(ev, "V") if ev else []
    # 1X2 sin margen
    p1x2 = None
    for m in ms:
        if m["mercado"] == "Full Time" and len(m["opciones"]) == 3:
            inv = {o[0]: 1 / o[1] for o in m["opciones"]}
            s = sum(inv.values()); p1x2 = {k: v / s for k, v in inv.items()}
    for m in ms:
        nom = m["mercado"] or ""
        grupos = {}
        for (lab, c, lin) in m["opciones"]:
            grupos.setdefault(lin, []).append((lab, c))
        for lin, ops in grupos.items():
            if len(ops) != 2 and nom not in ("Double Chance",):
                continue
            pm = quitar_margen([c for _, c in ops], "potencia") if len(ops) == 2 else None
            s = 1 if pm else None
            for idx, (lab, c) in enumerate(ops):
                if not (1.25 <= c <= 1.60):
                    continue
                if s:
                    pv = pm[idx]
                elif nom == "Double Chance" and p1x2:
                    pv = sum(p1x2.get(k, 0) for k in lab)
                else:
                    continue
                mas = (lab or "").lower().startswith(("over", "m\u00e1s"))
                datos = ""
                prom = None
                f = None
                if nom == "Total Goals" and lin:
                    f = lambda x, a=mas, L=lin: ((x[0] + x[1]) > L) == a
                elif nom == "Total Corners" and lin:
                    f = lambda x, a=mas, L=lin: None if x[2].get("corners") is None else ((x[2]["corners"] + x[3]["corners"]) > L) == a
                elif nom == "Total Cards" and lin:
                    f = lambda x, a=mas, L=lin: None if x[2].get("amarillas") is None else ((contar_tarjetas(x[2]["amarillas"], x[2].get("rojas")) + contar_tarjetas(x[3]["amarillas"], x[3].get("rojas"))) > L) == a
                elif nom.startswith("Total Goals by ") and lin:
                    eq = nom[15:]
                    if oddspapi.parecido(eq, loc) >= 0.72:
                        fl = lambda x, a=mas, L=lin: (x[0] > L) == a
                        fv = lambda x, a=mas, L=lin: (x[1] > L) == a
                    else:
                        fl = lambda x, a=mas, L=lin: (x[1] > L) == a
                        fv = lambda x, a=mas, L=lin: (x[0] > L) == a
                    a1, n1 = tasa(hl, fl); a2, n2 = tasa(hv, fv)
                    datos = f"{a1}/{n1} {a2}/{n2}"
                    lg = liga_de(el) if el else None
                    if lg:
                        casa, fuera = tuplas_liga(lg)
                        x1, y1 = tasa(casa, fl); x2, y2 = tasa(fuera, fv)
                        prom = (x1 + x2) / (y1 + y2) if (y1 + y2) >= 30 else None
                elif nom == "Both Teams To Score":
                    si = (lab or "").lower().startswith(("yes", "s"))
                    f = lambda x, a=si: ((x[0] > 0 and x[1] > 0) == a)
                elif nom in ("Full Time", "Draw No Bet", "Double Chance"):
                    def gana(x, lado, k=lab):
                        r = "1" if x[0] > x[1] else ("X" if x[0] == x[1] else "2")
                        return r
                    # rachas del local en casa y del visitante fuera vistas desde el lado del local
                    rl = ["1" if x[0] > x[1] else ("X" if x[0] == x[1] else "2") for x in hl]
                    rv = ["2" if x[0] > x[1] else ("X" if x[0] == x[1] else "1") for x in hv]
                    ok = lambda r, k=lab, nm=nom: (r in k) if nm == "Double Chance" else (r == k if nm == "Full Time" else (None if r == "X" else r == k))
                    a1 = sum(1 for r in rl if ok(r)); n1 = sum(1 for r in rl if ok(r) is not None)
                    a2 = sum(1 for r in rv if ok(r)); n2 = sum(1 for r in rv if ok(r) is not None)
                    datos = f"{a1}/{n1} {a2}/{n2}"
                if f is not None:
                    a1, n1 = tasa(hl, f); a2, n2 = tasa(hv, f)
                    datos = f"{a1}/{n1} {a2}/{n2}"
                    lg = liga_de(el) if el else (liga_de(ev) if ev else None)
                    if lg:
                        casa, _ = tuplas_liga(lg)
                        x1, y1 = tasa(casa, f)
                        prom = x1 / y1 if y1 >= 30 else None
                if not datos:
                    continue
                try:
                    a1, n1, a2, n2 = [int(x) for x in datos.replace("/", " ").split()]
                except ValueError:
                    continue
                hit = (a1 + a2) / (n1 + n2) if n1 + n2 else None
                tm = "goles" if nom in ("Full Time", "Draw No Bet", "Double Chance", "Both Teams To Score") else tipo_mercado(nom)
                enc = encoger_racha(a1 + a2, n1 + n2, prom, tm) if prom is not None else None
                pf = prob_final(pv, enc, prom, tm)
                t3 = tres_numeros(pf, c)
                filas.append({"inicio": e["inicio"], "partido": e["nombre"], "liga": oddspapi.liga_de_betplay(e), "mercado": nom,
                              "sel": f"{lab} {lin or ''}".strip(), "cuota": c, "p_bp": round(pv, 3), "datos": datos,
                              "hit": round(hit, 2) if hit is not None else None, "n": n1 + n2,
                              "prom_liga": round(prom, 3) if prom is not None else None,
                              "racha_encogida": round(enc, 3) if enc is not None else None, **t3})
print("BRUTAS", len(filas))
# Probabilidad = mercado sin margen (potencia) + ajuste chico por racha encogida (src/probabilidad.py).
# Se listan las de 64 % o más; "diferencia" (prob − equilibrio) casi siempre sale negativa: es el costo del margen.
filas = [f for f in filas if f["prob"] >= 0.64 and f["n"] >= 10]
filas.sort(key=lambda f: (f["inicio"], f["partido"], -f["diferencia"]))
for f in filas:
    print("CAND", f["inicio"], "|", f["partido"], "|", f["liga"], "|", f["mercado"], "|", f["sel"], "@", f["cuota"], "| bp", f["p_bp"], "| datos", f["datos"], "hit", f["hit"], "| liga", f["prom_liga"], "| prob", f["prob"], "equil", f["equilibrio"], "dif", f["diferencia"])
json.dump(filas, open("candidatas.json", "w"), ensure_ascii=False)
