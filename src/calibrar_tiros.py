"""Prueba hacia atrás del modelo de remates, a puerta, faltas, atajadas, córners y tarjetas con datos de ESPN.

Para cada partido usa SOLO los partidos anteriores de cada equipo (últimos 10 en casa / fuera):
  esperado equipo = (a favor del equipo en esa condición + en contra del rival en la suya) / 2
Luego elige el factor de varianza (binomial negativa, var = f·μ) que mejor explica los resultados
y revisa si las probabilidades de "más de X" salen calibradas.

Uso: python -m src.calibrar_tiros   -> escribe docs/calibracion_tiros.md
"""
import json
import math
import os
from collections import defaultdict

RUTA = os.path.join("docs", "data", "espn_partidos.json")
SALIDA = os.path.join("docs", "calibracion_tiros.md")
STATS = ["remates", "a_puerta", "faltas", "atajadas", "corners", "amarillas"]
MIN_PREVIOS = 5
FACTORES = [1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.8, 2.0, 2.3, 2.6]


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
    partidos = sorted(json.load(open(RUTA, encoding="utf-8"))["partidos"].values(), key=lambda p: p["fecha"])
    partidos = [p for p in partidos if p["liga"] not in ("Champions League", "Europa League", "Conference League", "Libertadores", "Sudamericana")]
    hist = defaultdict(lambda: {"casa": [], "fuera": []})
    casos = defaultdict(list)  # stat -> [(mu, real)]
    for p in partidos:
        L, V = (p["liga"], p["local"]), (p["liga"], p["visita"])
        hc, hf = hist[L]["casa"][-10:], hist[V]["fuera"][-10:]
        if len(hc) >= MIN_PREVIOS and len(hf) >= MIN_PREVIOS:
            for s in STATS:
                def prom(filas, c):
                    v = [f[c] for f in filas if f.get(c) is not None]
                    return sum(v) / len(v) if v else None
                a_f, a_c = prom(hc, s), prom(hc, s + "_contra")
                b_f, b_c = prom(hf, s), prom(hf, s + "_contra")
                rl, rv = p["local_stats"].get(s), p["visita_stats"].get(s)
                if None in (a_f, a_c, b_f, b_c, rl, rv):
                    continue
                mu_l, mu_v = (a_f + b_c) / 2, (b_f + a_c) / 2
                casos[s + " local"].append((mu_l, rl))
                casos[s + " visita"].append((mu_v, rv))
                casos[s + " total"].append((mu_l + mu_v, rl + rv))
        for yo, rival, cond, clave in (("local", "visita", "casa", L), ("visita", "local", "fuera", V)):
            fila = {}
            for s in STATS:
                fila[s] = p[yo + "_stats"].get(s)
                fila[s + "_contra"] = p[rival + "_stats"].get(s)
            hist[clave][cond].append(fila)

    out = ["# Calibración de remates, a puerta, faltas, atajadas, córners y tarjetas (ESPN)", "",
           "Prueba hacia atrás: cada partido se predice solo con partidos anteriores (últimos 10 casa/fuera, mínimo 5).", "",
           "| Mercado | n | Esperado medio | Real medio | Sesgo | Mejor factor de varianza | Calibración (prometido → real por tramo) |",
           "|---|---|---|---|---|---|---|"]
    resumen = {}
    for s, cs in sorted(casos.items()):
        if len(cs) < 50:
            continue
        mu_m = sum(c[0] for c in cs) / len(cs)
        re_m = sum(c[1] for c in cs) / len(cs)
        # corrige el sesgo medio antes de buscar la varianza
        k_sesgo = re_m / mu_m if mu_m else 1
        mejor = max(FACTORES, key=lambda f: sum(math.log(max(nb_pmf(int(c[1]), max(c[0] * k_sesgo, 0.05), f), 1e-12)) for c in cs))
        # calibración en la línea más cercana a la media (x.5)
        linea = math.floor(re_m) + 0.5
        tramos = defaultdict(lambda: [0, 0, 0.0])
        for mu, real in cs:
            pr = p_mas(linea, max(mu * k_sesgo, 0.05), mejor)
            b = min(int(pr * 5), 4)
            tramos[b][0] += 1
            tramos[b][1] += 1 if real > linea else 0
            tramos[b][2] += pr
        cal = "; ".join(f"{t[2] / t[0]:.0%}→{t[1] / t[0]:.0%} (n{t[0]})" for _, t in sorted(tramos.items()) if t[0] >= 15)
        out.append(f"| {s} (línea {linea}) | {len(cs)} | {mu_m:.2f} | {re_m:.2f} | ×{k_sesgo:.2f} | {mejor} | {cal} |")
        resumen[s] = {"n": len(cs), "sesgo": round(k_sesgo, 3), "factor": mejor}
    out += ["", "## Cómo usarlo",
            "- Multiplica el esperado por el 'Sesgo' del mercado y usa su 'Mejor factor de varianza' en la binomial negativa.",
            "- Si la calibración por tramos sale con diferencias de más de 5 puntos, no apuestes ese mercado todavía.",
            "- En copas europeas no uses estos promedios sin revisar el sesgo de liga (ver notas)."]
    open(SALIDA, "w", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump(resumen, open(os.path.join("docs", "data", "factores_tiros.json"), "w"), indent=1)
    print("\n".join(out))


if __name__ == "__main__":
    main()
