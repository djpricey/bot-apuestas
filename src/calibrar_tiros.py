"""Prueba hacia atrás del modelo de remates, a puerta, faltas, atajadas, córners y amarillas con datos de ESPN.

Cada partido se predice SOLO con partidos anteriores:
  base = (a favor del equipo en su condición + en contra del rival en la suya) / 2   (últimos 10)
  esperado = w·base + (1−w)·media de la liga (últimos 150 partidos)
Se elige w y el factor de varianza (binomial negativa, var = f·μ) por máxima verosimilitud y se revisa
la calibración por tramos. Escribe docs/calibracion_tiros.md y docs/data/factores_tiros.json.
"""
import json
import math
import os
from collections import defaultdict

RUTA = os.path.join("docs", "data", "espn_partidos.json")
SALIDA = os.path.join("docs", "calibracion_tiros.md")
STATS = ["remates", "a_puerta", "faltas", "atajadas", "corners", "amarillas"]
MIN_PREVIOS = 5
COPAS = ("Champions League", "Europa League", "Conference League", "Libertadores", "Sudamericana")


def nb_pmf(k, mu, f):
    """Binomial negativa con media mu y varianza f·mu (f=1 -> Poisson)."""
    if f <= 1.0001:
        return math.exp(-mu + k * math.log(mu) - math.lgamma(k + 1)) if mu > 0 else (1.0 if k == 0 else 0.0)
    r = mu / (f - 1)
    p = r / (r + mu)
    return math.exp(math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1) + r * math.log(p) + k * math.log(1 - p))


def p_mas(linea, mu, f):
    return 1 - sum(nb_pmf(k, mu, f) for k in range(int(math.floor(linea)) + 1))


def main():
    from .espn import valido
    ps=sorted(json.load(open(RUTA, encoding="utf-8"))["partidos"].values(),key=lambda p:p["fecha"])
    ps=[p for p in ps if p["liga"] not in COPAS and valido(p)]
    hist=defaultdict(lambda:{"casa":[],"fuera":[]}); liga=defaultdict(lambda:defaultdict(list))
    casos=defaultdict(list)
    def prom(f,c):
        v=[x[c] for x in f if x.get(c) is not None]; return sum(v)/len(v) if v else None
    for p in ps:
        L,V=(p["liga"],p["local"]),(p["liga"],p["visita"])
        hc,hf=hist[L]["casa"][-10:],hist[V]["fuera"][-10:]
        if len(hc)>=MIN_PREVIOS and len(hf)>=MIN_PREVIOS:
            for s in STATS:
                a_f,a_c,b_f,b_c=prom(hc,s),prom(hc,s+"_contra"),prom(hf,s),prom(hf,s+"_contra")
                rl,rv=p["local_stats"].get(s),p["visita_stats"].get(s)
                ml=liga[p["liga"]][s+"_l"][-150:]; mv=liga[p["liga"]][s+"_v"][-150:]
                if None in (a_f,a_c,b_f,b_c,rl,rv) or len(ml)<30: continue
                gl,gv=sum(ml)/len(ml),sum(mv)/len(mv)
                casos[s+" local"].append(((a_f+b_c)/2,gl,rl)); casos[s+" visita"].append(((b_f+a_c)/2,gv,rv))
                casos[s+" total"].append(((a_f+b_c)/2+(b_f+a_c)/2,gl+gv,rl+rv))
        for s in STATS:
            if p["local_stats"].get(s) is not None and p["visita_stats"].get(s) is not None:
                liga[p["liga"]][s+"_l"].append(p["local_stats"][s]); liga[p["liga"]][s+"_v"].append(p["visita_stats"][s])
        for yo,ri,cond,cl in (("local","visita","casa",L),("visita","local","fuera",V)):
            hist[cl][cond].append({**{s:p[yo+"_stats"].get(s) for s in STATS},**{s+"_contra":p[ri+"_stats"].get(s) for s in STATS}})
    W=[0.2,0.35,0.5,0.65,0.8,1.0]; F=[1.0,1.2,1.4,1.6,1.8,2.0,2.3,2.6,3.0,3.5,4.0]
    res={}
    out=["# Calibración de remates, a puerta, faltas, atajadas, córners y amarillas (ESPN)", "", "Prueba hacia atrás sin mirar el futuro. w = peso de los promedios del equipo (el resto es la media de la liga); f = factor de varianza.", "", "| Mercado | n | w | f | Línea | Prometido → real por tramo |", "|---|---|---|---|---|---|"]
    for s,cs in sorted(casos.items()):
        best=None
        for w in W:
            for f in F:
                ll=sum(math.log(max(nb_pmf(int(r),max(w*m+(1-w)*g,0.05),f),1e-12)) for m,g,r in cs)
                if best is None or ll>best[0]: best=(ll,w,f)
        _,w,f=best
        re_m=sum(c[2] for c in cs)/len(cs); lin=math.floor(re_m)+0.5
        tr=defaultdict(lambda:[0,0,0.0])
        for m,g,r in cs:
            pr=p_mas(lin,max(w*m+(1-w)*g,0.05),f); b=min(int(pr*10),9); tr[b][0]+=1; tr[b][1]+=r>lin; tr[b][2]+=pr
        cal="; ".join(f"{t[2]/t[0]:.0%}→{t[1]/t[0]:.0%}(n{t[0]})" for _,t in sorted(tr.items()) if t[0]>=40)
        out.append(f"| {s} | {len(cs)} | {w} | {f} | {lin} | {cal} |")
        res[s]={"n":len(cs),"peso_equipo":w,"factor":f}

    out += ["", "Lectura: si en un tramo lo prometido y lo real difieren más de 5 puntos con n ≥ 100, ese mercado aún no es confiable en ese rango."]
    open(SALIDA, "w", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump(res, open(os.path.join("docs", "data", "factores_tiros.json"), "w"), indent=1)
    print("\n".join(out))


if __name__ == "__main__":
    main()
