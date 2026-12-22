"""Cómo se calcula la probabilidad de un pick (fase 3 del plan de mejoras, 22-dic-2026).

1) Quitar el margen con el método POTENCIA (o Shin) en vez del proporcional: el proporcional le regala
   probabilidad a las cuotas largas (sesgo favorito-cola) y fabrica "errores de precio" falsos.
2) Encoger las rachas hacia el promedio de la liga: p = (aciertos + K·promedio_liga) / (n + K).
   K medido con 6.206 partidos de ESPN (jul–dic 2026): remates, tiros a puerta y amarillas 30; córners 60; goles 120.
   Ejemplo: 15 de 16 en remates con liga al 72 % -> 80 %, no 94 %.
3) Partir del MERCADO: p_final = p_mercado + w·(p_racha_encogida − p_promedio_liga), con tope de ±4 puntos.
   w provisional según lo que la racha aportó en la prueba (goles 0, córners 0.1, amarillas 0.25, remates/a puerta 0.4).
   Cuando haya 100 picks con cuota de cierre (cierre.py) por mercado, w se vuelve a estimar con esos datos.
4) Siempre se muestran tres números: probabilidad, equilibrio (1/cuota) y diferencia.
"""
import math

K_RACHA = {"remates": 30, "a_puerta": 30, "tarjetas": 30, "amarillas": 30, "corners": 60, "goles": 120}
W_AJUSTE = {"remates": 0.4, "a_puerta": 0.4, "tarjetas": 0.25, "amarillas": 0.25, "corners": 0.1, "goles": 0.0}
TOPE_AJUSTE = 0.04


def quitar_margen(cuotas, metodo="potencia"):
    """Probabilidades sin margen de un mercado completo (todas sus opciones)."""
    inv = [1.0 / c for c in cuotas]
    if metodo == "proporcional" or len(cuotas) < 2:
        s = sum(inv)
        return [x / s for x in inv]
    if metodo == "shin":
        s = sum(inv)
        n = len(cuotas)
        lo, hi = 0.0, 0.4
        for _ in range(60):  # z tal que las probabilidades de Shin sumen 1
            z = (lo + hi) / 2
            ps = [(math.sqrt(z * z + 4 * (1 - z) * (x * x) / s) - z) / (2 * (1 - z)) for x in inv]
            if sum(ps) > 1:
                lo = z
            else:
                hi = z
        return ps
    # potencia: p_i = inv_i^k con k tal que sumen 1
    lo, hi = 0.5, 3.0
    for _ in range(60):
        k = (lo + hi) / 2
        if sum(x ** k for x in inv) > 1:
            lo = k
        else:
            hi = k
    return [x ** k for x in inv]


def encoger_racha(aciertos, n, prom_liga, mercado):
    """Racha encogida hacia el promedio de la liga (n = partidos de los dos equipos juntos)."""
    k = K_RACHA.get(mercado, 60)
    if prom_liga is None:
        return None
    return (aciertos + k * prom_liga) / (n + k)


def prob_final(p_mercado, p_racha_enc, prom_liga, mercado):
    """Parte del mercado y suma un ajuste pequeño por la racha (con tope)."""
    if p_mercado is None:
        return None
    if p_racha_enc is None or prom_liga is None:
        return p_mercado
    aj = W_AJUSTE.get(mercado, 0.0) * (p_racha_enc - prom_liga)
    aj = max(-TOPE_AJUSTE, min(TOPE_AJUSTE, aj))
    return min(0.99, max(0.01, p_mercado + aj))


def tres_numeros(p, cuota):
    """Probabilidad, equilibrio (1/cuota) y diferencia en puntos: lo que se publica junto a cada pick."""
    eq = 1.0 / cuota
    return {"prob": round(p, 3), "equilibrio": round(eq, 3), "diferencia": round(p - eq, 3), "ev": round(p * cuota - 1, 3)}


def prob_completar(probs):
    """Probabilidad de completar una escalera (producto de las probabilidades de los escalones)."""
    out = 1.0
    for p in probs:
        out *= p
    return out


def tipo_mercado(nombre):
    n = (nombre or "").lower()
    if "shots on target" in n or "a puerta" in n:
        return "a_puerta"
    if "shot" in n or "remate" in n:
        return "remates"
    if "corner" in n or "córner" in n:
        return "corners"
    if "card" in n or "tarjeta" in n:
        return "tarjetas"
    return "goles"
