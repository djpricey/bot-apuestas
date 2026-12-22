"""Corrida diaria: descarga, re-ajusta, se evalúa y publica probabilidades."""
import json
import glob
import os
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from .config import DIAS_HISTORIA, XI_CANDIDATOS, EDGE_MIN
from .datos import descargar_resultados, descargar_proximos, descargar_selecciones, leer_manual, descargar_estadisticas
from . import estadisticas
from .modelo import ajustar, goles_esperados, probabilidades, implicitas, logloss, resultado
from .evaluar import walk_forward, metricas, mejor_peso, backtest_anidado
from .libro import correr as correr_libro
from . import apifutbol
from . import oddspapi
from . import kambi
from . import mercados as mc
from . import analisis as an
import math
from zoneinfo import ZoneInfo

PESO_SIN_HISTORIA = 0.0  # sin cuotas pasadas para validar el modelo, se usa solo el mercado (y no se publica 'valor')

SALIDA = os.path.join(os.path.dirname(__file__), "..", "docs", "data")
TZ = timezone(timedelta(hours=-5))  # Colombia


def _r(x, n=3):
    try:
        if x is None or (isinstance(x, float) and not np.isfinite(x)):
            return None
        return round(float(x), n)
    except (TypeError, ValueError):
        return None


def elegir_xi(liga_df, hoy):
    """Prueba cada 'olvido' en los últimos 120 días y se queda con el mejor."""
    mejor, mejor_ll = XI_CANDIDATOS[1], None
    desde = hoy - pd.Timedelta(days=120)
    for xi in XI_CANDIDATOS:
        pred = walk_forward(liga_df, xi, desde, paso_dias=14)
        if len(pred) < 40:
            continue
        ll = np.mean([logloss([r.p1, r.px, r.p2], resultado(r.hg, r.ag)) for r in pred.itertuples()])
        if mejor_ll is None or ll < mejor_ll:
            mejor, mejor_ll = xi, ll
    return mejor


def calificar_en_vivo(resultados):
    """Busca los resultados de las predicciones guardadas en días anteriores."""
    filas = []
    for f in sorted(glob.glob(os.path.join(SALIDA, "predicciones", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            preds = json.load(fh).get("partidos", [])
        for p in preds:
            fecha = pd.Timestamp(p["fecha"])
            m = resultados[(resultados["liga"] == p["liga"]) & (resultados["home"] == p["local"]) &
                           (resultados["away"] == p["visita"]) &
                           ((resultados["fecha"] - fecha).abs() <= pd.Timedelta(days=2))]
            if m.empty:
                continue
            r = m.iloc[0]
            filas.append({"fecha": p["fecha"], "liga": p["liga"], "home": p["local"], "away": p["visita"],
                          "p1": p["p1"], "px": p["px"], "p2": p["p2"], "over25": p["over25"],
                          "c1": p.get("c1"), "cx": p.get("cx"), "c2": p.get("c2"),
                          "w": p.get("peso_modelo") if p.get("peso_modelo") is not None else 1.0,  # el peso que se usó ese día
                          "hg": float(r["hg"]), "ag": float(r["ag"])})
    return pd.DataFrame(filas).drop_duplicates(subset=["liga", "home", "away", "fecha"]) if filas else pd.DataFrame()


def elegir_escalera(partidos, ahora_iso=""):
    """Pick del reto escalera: lo más probable con cuota entre 1.25 y 1.60, del día más cercano."""
    cands = []
    for p in partidos:
        if p.get("solo_mercado") or p.get("desactualizado") or (ahora_iso and (p.get("inicio") or "") <= ahora_iso):
            continue
        f = p.get("final") or [p["p1"], p["px"], p["p2"]]
        nom = f"{p['local']} vs {p['visita']}"
        base = {"fecha": p["fecha"], "liga": p["liga"], "partido": nom}
        for lab, pj, c in ((f"Gana {p['local']}", f[0], p.get("c1")), (f"Gana {p['visita']}", f[2], p.get("c2"))):
            if c and 1.25 <= c <= 1.60 and pj >= 0.65 and c >= 1.04 / pj:
                cands.append({**base, "seleccion": lab, "prob": _r(pj), "cuota_ref": c, "cuota_minima": _r(1.04 / pj, 2)})
        for lab, pj in ((f"{p['local']} o empate", f[0] + f[1]), (f"{p['visita']} o empate", f[2] + f[1])):
            if False:  # sin cuota real de doble oportunidad no se puede comprobar que pague
                cands.append({**base, "seleccion": lab, "prob": _r(pj), "cuota_ref": None, "cuota_minima": _r(1.04 / pj, 2)})
        if p.get("co25") and p.get("cu25"):
            mk = 1 / p["co25"] / (1 / p["co25"] + 1 / p["cu25"])
            w = p.get("peso_modelo") or 0
            po = w * p["over25"] + (1 - w) * mk
            for lab, pj, c in (("Más de 2.5 goles", po, p["co25"]), ("Menos de 2.5 goles", 1 - po, p["cu25"])):
                if 1.25 <= c <= 1.60 and pj >= 0.65 and c >= 1.04 / pj:
                    cands.append({**base, "seleccion": f"{lab} ({nom})", "prob": _r(pj), "cuota_ref": c, "cuota_minima": _r(1.04 / pj, 2)})
    if not cands:
        return None
    dia = min(c["fecha"] for c in cands)
    del_dia = sorted([c for c in cands if c["fecha"] == dia], key=lambda c: -c["prob"])
    elegido = dict(del_dia[0])
    elegido["alternativas"] = del_dia[1:3]
    from .probabilidad import tres_numeros
    elegido.update({k: v for k, v in tres_numeros(elegido["prob"], elegido["cuota_ref"]).items() if k != "prob"})
    elegido["prob_completar_5"] = round(elegido["prob"] ** 5, 3)
    elegido["sin_ventaja"] = elegido["ev"] < 0.04
    elegido["nota"] = ("Solo estadística (pick automático del modelo, no el escalón del analista): revisa bajas y alineaciones. "
                       + ("Sin ventaja: paga menos de lo que vale." if elegido["sin_ventaja"] else ""))
    return elegido


def main():
    os.makedirs(os.path.join(SALIDA, "predicciones"), exist_ok=True)
    ahora = datetime.now(TZ)
    hoy = pd.Timestamp(ahora.date())
    print("Descargando resultados…")
    res = descargar_resultados()
    if res.empty:
        raise SystemExit("No se pudo descargar ningún resultado; no se actualiza nada.")
    res = res[res["fecha"] >= hoy - pd.Timedelta(days=DIAS_HISTORIA)]
    try:
        from .datos import cobertura_cuotas
        print("  partidos con cuota 1X2 por liga (%):", cobertura_cuotas(res))
    except Exception as e:  # noqa: BLE001
        print("  cobertura de cuotas: no se pudo medir", repr(e)[:100])
    print("Descargando selecciones…")
    sel_res, sel_prox = descargar_selecciones()
    man_res, man_prox = leer_manual(os.path.join(SALIDA, "..", "selecciones_manual.csv"))
    sel_res = pd.concat([x for x in (sel_res, man_res) if not x.empty], ignore_index=True) if (not sel_res.empty or not man_res.empty) else pd.DataFrame()
    if not sel_res.empty:
        sel_res = sel_res.sort_values("fecha").drop_duplicates(subset=["fecha", "home", "away"], keep="last")
        sel_res = sel_res[sel_res["fecha"] >= hoy - pd.Timedelta(days=4 * 365)]
        res = pd.concat([res, sel_res], ignore_index=True)
    print(f"  {len(res)} partidos jugados en {res['liga'].nunique()} ligas")
    print("Consultando API-Football…")
    equipos_sel = set(sel_res["home"]) | set(sel_res["away"]) if not sel_res.empty else set()
    api_res, api_prox, BAJAS = apifutbol.datos([(hoy - pd.Timedelta(days=1)).strftime("%Y-%m-%d"), hoy.strftime("%Y-%m-%d"),
                                                (hoy + pd.Timedelta(days=1)).strftime("%Y-%m-%d")], equipos_sel)
    # Apuestas del bot que siguen pendientes de días anteriores: se buscan sus resultados (1 consulta por fecha)
    try:
        with open(os.path.join(SALIDA, "apuestas_bot.json"), encoding="utf-8") as fh:
            _pend = [a["fecha"] for a in json.load(fh).get("apuestas", []) if a.get("estado") == "pendiente"]
    except (OSError, ValueError):
        _pend = []
    _ayer = (hoy - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    _viejas = sorted({f for f in _pend if f < _ayer and f >= (hoy - pd.Timedelta(days=21)).strftime("%Y-%m-%d")})
    if _viejas:
        print(f"  buscando resultados de apuestas pendientes: {_viejas}")
        apifutbol.resultados_de(_viejas)
    sel_api = pd.DataFrame(apifutbol.SEL_TERMINADOS)
    if not sel_api.empty:
        print(f"  {len(sel_api)} resultados de selecciones desde API-Football (para liquidar)")
    # Liga BetPlay: el plan gratis no da la temporada actual, así que se guarda día a día
    ruta_col = os.path.join(SALIDA, "colombia_resultados.csv")
    col = pd.read_csv(ruta_col, parse_dates=["fecha"]) if os.path.exists(ruta_col) else pd.DataFrame()
    if not api_res.empty:
        col = pd.concat([col, api_res], ignore_index=True).drop_duplicates(subset=["fecha", "home", "away"], keep="last")
        col.to_csv(ruta_col, index=False)
    if not col.empty:
        print(f"  Liga BetPlay: {len(col)} resultados guardados")
        res = pd.concat([res, col], ignore_index=True)
    print("Descargando próximos partidos…")
    prox = descargar_proximos()
    print(f"  próximos sin filtrar: {len(prox)}" + (f" ({prox['fecha'].min()} a {prox['fecha'].max()})" if not prox.empty else ""))
    extra = [x for x in (sel_prox, api_prox, man_prox) if not x.empty]  # el manual va último: gana en los duplicados
    if extra:
        prox = pd.concat([prox] + extra, ignore_index=True) if not prox.empty else pd.concat(extra, ignore_index=True)
        prox = prox.drop_duplicates(subset=["liga", "fecha", "home", "away"], keep="last")
    if not prox.empty:
        prox = prox[(prox["fecha"] >= hoy) & (prox["fecha"] <= hoy + pd.Timedelta(days=7))]
    print(f"  {len(prox)} partidos próximos")
    print("Consultando Pinnacle (OddsPapi)…")
    PIN = {}
    ligas_bp = {}
    try:
        # Qué ligas juegan hoy y mañana según BetPlay (no depende de API-Football)
        lim = (ahora + pd.Timedelta(days=2)).isoformat()
        lista_bp = kambi.partidos_futbol()
        print(f"  BetPlay: {len(lista_bp)} partidos en la lista completa (país por país)")
        try:
            from . import espn as _espn
            faltan = _espn.faltantes_en_betplay(lista_bp, ahora.strftime("%Y%m%d"))
            with open(os.path.join(SALIDA, "faltan_betplay.json"), "w", encoding="utf-8") as fh:
                json.dump({"fecha": ahora.strftime("%Y-%m-%d"), "faltan": faltan}, fh, ensure_ascii=False, indent=1)
            print(f"  ESPN vs BetPlay: {len(faltan)} partidos de hoy de nuestras ligas que no están en BetPlay (ver faltan_betplay.json)")
        except Exception as e:  # noqa: BLE001
            print("  ESPN vs BetPlay: no se pudo cruzar", repr(e)[:150])
        for ev in lista_bp:
            if (ev.get("inicio") or "9") <= lim:
                l = oddspapi.liga_de_betplay(ev)
                if l:
                    ligas_bp[l] = ligas_bp.get(l, 0) + 1
        print(f"  BetPlay: ligas con partidos en 48 h: {ligas_bp}")
        # Lista de partidos desde BetPlay: reemplaza a API-Football (suspendida) y al fixtures.csv viejo
        try:
            from . import proximos_bp
            bp = proximos_bp.proximos(lista_bp, res, ahora)
            if not bp.empty:
                prox = pd.concat([prox, bp], ignore_index=True) if not prox.empty else bp.reset_index(drop=True)
                prox = prox.drop_duplicates(subset=["liga", "fecha", "home", "away"], keep="first").reset_index(drop=True)
                print(f"  {len(prox)} partidos próximos con la lista de BetPlay")
        except Exception as e:  # noqa: BLE001
            print("  BetPlay → bot: no se pudo armar la lista", repr(e)[:200])
    except Exception as e:  # noqa: BLE001
        print("  BetPlay: no se pudo leer la lista de partidos", repr(e)[:150])
    try:
        PIN = oddspapi.cuotas_pinnacle(prox, ahora, ligas_betplay=ligas_bp)
    except Exception as e:  # noqa: BLE001  (nunca tumbar la corrida por la fuente de cuotas)
        print(f"  oddspapi: error inesperado ({e}); se sigue sin Pinnacle")
    for i, d in PIN.items():
        # Pinnacle es la referencia más afilada: reemplaza las cuotas promedio cuando existe
        for campo, val in (("c1", d.get("c1")), ("cx", d.get("cx")), ("c2", d.get("c2"))):
            if val:
                prox.at[i, campo] = val
        if "2.5" in d.get("totales", {}):
            prox.at[i, "o25"], prox.at[i, "u25"] = d["totales"]["2.5"]

    params, evaluacion, fuerzas, todas_pred, pesos = {}, {}, {}, [], {}
    for liga, d in res.groupby("liga"):
        d = d.sort_values("fecha")
        bt, xi, w, aprendido = backtest_anidado(d, hoy, XI_CANDIDATOS, PESO_SIN_HISTORIA)
        p = ajustar(d, hoy + pd.Timedelta(days=1), xi)
        if p is None:
            continue
        params[liga] = p
        sin_hist = not aprendido
        pesos[liga] = w
        if not bt.empty:
            todas_pred.append(bt)
        m = metricas(bt, w) if not bt.empty else {"n": 0}
        m["xi"] = xi
        m["peso_aprendido"] = not sin_hist
        m["partidos_usados"] = int(len(d))
        evaluacion[liga] = m
        inv = {v: k for k, v in p["idx"].items()}
        tabla = []
        for i in range(len(inv)):
            if p["peso"][i] < 3:
                continue
            tabla.append({"equipo": inv[i], "ataque": _r(p["att"][i], 2), "defensa": _r(p["de"][i], 2),
                          "fuerza": _r(p["att"][i] / p["de"][i], 2)})
        fuerzas[liga] = {"local": _r(p["home"], 2), "goles_partido": _r(2 * p["media"], 2),
                         "equipos": sorted(tabla, key=lambda x: -x["fuerza"])}
        print(f"  {liga}: xi={xi} peso_modelo={w} n={m.get('n')} ll_modelo={m.get('logloss_modelo_mismos')} ll_mercado={m.get('logloss_mercado')} ll_comb={m.get('logloss_combinado')} roi={m.get('roi_valor')}")

    # ---- córners y tarjetas: modelo con datos reales + prueba contra el último año
    MERC, CALIB = {}, {}
    for liga, d in res.groupby("liga"):
        if "co_l" not in d.columns or d["co_l"].notna().sum() < 200:
            continue
        d = d.dropna(subset=["co_l", "co_v"]).sort_values("fecha")
        bt = mc.backtest(d, hoy - pd.Timedelta(days=365))
        CALIB[liga] = mc.calibracion(bt)
        MERC[liga] = mc.ajustar_liga(d, hoy + pd.Timedelta(days=1))
        print(f"  {liga} córners/tarjetas: " + ", ".join(f"{k} n={v['n']} respaldado={v['respaldado']}" for k, v in CALIB[liga].items()))

    global_bt = {"n": 0}
    if todas_pred:
        tp = pd.concat(todas_pred, ignore_index=True)
        global_bt = metricas(tp)  # usa el peso de cada bloque (columna w)
        global_bt["apuestas_por_liga"] = {l: {"n": x.get("apuestas_valor", 0), "roi": x.get("roi_valor"), "ic95": x.get("roi_ic95")}
                                          for l, x in evaluacion.items() if x.get("apuestas_valor")}
        global_bt["peso_modelo_promedio"] = round(float(np.mean(list(pesos.values()))), 2) if pesos else None

    # ---- predicciones de los próximos 7 días
    partidos = []
    RL = {l: g for l, g in res.groupby("liga")}
    for r in prox.itertuples():
        p = params.get(r.liga)
        if p is None:
            continue
        neutral = bool(getattr(r, "neutral", False) is True)
        lam, mu, ok = goles_esperados(p, r.home, r.away, neutral)
        if not ok:
            print(f"  sin datos de {r.home} o {r.away} ({r.liga})")
            continue
        i_l, i_v = p["idx"].get(r.home), p["idx"].get(r.away)
        datos_ok = p["peso"][i_l] >= 6 and p["peso"][i_v] >= 6  # suficientes partidos recientes de ambos
        bj = BAJAS.get((r.liga, r.home, r.away), {"local": [], "visita": []})
        kl, kv = min(len(bj["local"]), 6), min(len(bj["visita"]), 6)
        # ajuste aproximado: cada baja quita algo de gol propio y regala algo al rival
        lam *= (1 - 0.025 * kl) * (1 + 0.015 * kv)
        mu *= (1 - 0.025 * kv) * (1 + 0.015 * kl)
        pr = probabilidades(lam, mu)
        # probabilidades extra para el análisis por datos
        _pm = [[math.exp(-lam) * lam ** i / math.factorial(i) * math.exp(-mu) * mu ** j / math.factorial(j) for j in range(11)] for i in range(11)]
        _tot = sum(sum(x) for x in _pm)
        pr["over15"] = 1 - sum(_pm[i][j] for i in range(11) for j in range(11) if i + j <= 1) / _tot
        pr["under35"] = sum(_pm[i][j] for i in range(11) for j in range(11) if i + j <= 3) / _tot
        _d = RL.get(r.liga)
        fl = an.forma(_d, r.home, r.fecha) if _d is not None else None
        fv = an.forma(_d, r.away, r.fecha) if _d is not None else None
        rec, nota_rec = an.recomendar(r.home, r.away, fl, fv, pr)
        _casa = {f"Gana {r.home}": r.c1, f"Gana {r.away}": r.c2, "Más de 2.5 goles": r.o25, "Menos de 2.5 goles": r.u25}
        for x in rec:
            c = _casa.get(x["seleccion"])
            if c is not None and pd.notna(c):
                x["cuota_casa"] = _r(c, 2)
                x["paga_suficiente"] = bool(float(c) >= x["cuota_minima"])
        h2 = an.h2h(_d, r.home, r.away, r.fecha) if _d is not None else []
        mk = implicitas(r.c1, r.cx, r.c2)
        w = pesos.get(r.liga, PESO_SIN_HISTORIA)
        valor = []
        comb = None
        if mk is not None:
            comb = w * np.array([pr["p1"], pr["px"], pr["p2"]]) + (1 - w) * mk
            for lab, pj, c in (("Local", comb[0], r.c1), ("Empate", comb[1], r.cx), ("Visita", comb[2], r.c2)):
                ev = pj * float(c) - 1
                # filtros de sensatez: nada de batacazos ni "ventajas" demasiado buenas para ser ciertas
                if EDGE_MIN <= ev <= 0.35 and pj >= 0.30 and datos_ok and evaluacion.get(r.liga, {}).get("peso_aprendido"):
                    valor.append({"seleccion": lab, "prob": _r(pj), "cuota": _r(c, 2), "ev": _r(ev)})
        if pd.notna(r.o25) and pd.notna(r.u25) and w >= 0.3 and evaluacion.get(r.liga, {}).get("peso_aprendido"):
            mo = (1 / float(r.o25)) / (1 / float(r.o25) + 1 / float(r.u25))
            po = w * pr["over25"] + (1 - w) * mo  # igual que en 1X2: mezcla modelo y mercado
            for lab, pj, c in (("Más de 2.5", po, r.o25), ("Menos de 2.5", 1 - po, r.u25)):
                ev = pj * float(c) - 1
                if EDGE_MIN <= ev <= 0.30 and pj >= 0.40 and datos_ok:
                    valor.append({"seleccion": lab, "prob": _r(pj), "cuota": _r(c, 2), "ev": _r(ev)})
        inicio = None
        hs = str(r.hora) if pd.notna(r.hora) else ""
        if len(hs) >= 4 and ":" in hs:
            tzf = getattr(r, "tz", None)
            zona = ZoneInfo(tzf) if isinstance(tzf, str) and tzf else (ZoneInfo("America/Bogota") if r.liga == "Selecciones" else ZoneInfo("Europe/London"))
            try:
                hh, mm = hs.split(":")[:2]
                inicio = datetime(r.fecha.year, r.fecha.month, r.fecha.day, int(hh), int(mm), tzinfo=zona).astimezone(TZ).isoformat(timespec="minutes")
            except ValueError:
                inicio = None
        props = []
        if r.liga in MERC:
            arb = getattr(r, "arbitro", None)
            arb = arb if isinstance(arb, str) and arb.strip() else None
            for x in mc.predecir(MERC[r.liga], r.home, r.away, arb):
                cal = CALIB[r.liga].get(x["mercado"], {})
                pa = mc.ajuste_por_tramo(CALIB[r.liga], x["mercado"], x["p_mas"])
                pl = max(pa, 1 - pa)
                if pl < 0.55:
                    continue
                props.append({"mercado": mc.NOMBRES[x["mercado"]], "clave": x["mercado"],
                              "seleccion": f"{'Más' if pa >= 0.5 else 'Menos'} de {x['linea']}",
                              "prob": _r(pl), "cuota_minima": _r(1.04 / pl, 2), "esperado": x["esperado"],
                              "respaldado": bool(cal.get("respaldado")), "backtest_n": cal.get("n"),
                              "datos": x["datos"]})
        partidos.append({
            "inicio": inicio,
            "mercados": props,
            "recomendacion": rec, "nota_recomendacion": nota_rec,
            "forma": {"local": fl, "visita": fv}, "h2h": h2,
            "fecha": r.fecha.strftime("%Y-%m-%d"),
            "hora_uk": str(r.hora) if (pd.notna(r.hora) and r.liga != "Selecciones") else "",
            "hora_col": str(r.hora) if (pd.notna(r.hora) and r.liga == "Selecciones" and str(r.hora) not in ("", "nan")) else "",
            "liga": r.liga, "local": r.home, "visita": r.away, "neutral": neutral,
            "p1": _r(pr["p1"]), "px": _r(pr["px"]), "p2": _r(pr["p2"]),
            "over25": _r(pr["over25"]), "btts": _r(pr["btts"]), "marcador": pr["marcador"],
            "goles_local": _r(lam, 2), "goles_visita": _r(mu, 2),
            "c1": _r(r.c1, 2), "cx": _r(r.cx, 2), "c2": _r(r.c2, 2), "co25": _r(r.o25, 2), "cu25": _r(r.u25, 2),
            "mercado": [_r(x) for x in mk] if mk is not None else None,
            "final": [_r(x) for x in comb] if comb is not None else None,
            "peso_modelo": w,
            "valor": valor,
            "bajas": bj,
            "pinnacle": oddspapi.resumen_pinnacle(PIN.get(r.Index)),
            "fuente_cuotas": "Pinnacle (OddsPapi)" if r.Index in PIN else ("promedio de casas" if mk is not None else None),
        })

    # Estadísticas por equipo (tiros, tiros a puerta, atajadas, córners, tarjetas, faltas) para el análisis
    try:
        extra = descargar_estadisticas()
        base_st = pd.concat([res, extra], ignore_index=True) if not extra.empty else res
        EST = estadisticas.generar(base_st, pd.Timestamp(hoy), SALIDA)
        for x in partidos:
            e = EST.get(x["liga"]) or {}
            if x["local"] in e and x["visita"] in e:
                x["stats"] = {"local_casa": e[x["local"]]["casa"], "visita_fuera": e[x["visita"]]["fuera"]}
    except Exception as e:  # noqa: BLE001 - nunca rompe la corrida
        print("  estadísticas: error", repr(e)[:200])

    # Copas internacionales (Libertadores, Sudamericana, Champions...): el bot no las modela, pero publica las cuotas de Pinnacle
    ya_c = {(x["local"], x["visita"]) for x in partidos}
    partidos.extend(x for x in oddspapi.COPAS if (x["local"], x["visita"]) not in ya_c)

    # Si esta corrida perdió partidos (p. ej. la API ya no tenía consultas), conserva los de la corrida anterior
    try:
        with open(os.path.join(SALIDA, "hoy.json"), encoding="utf-8") as fh:
            previos = json.load(fh).get("partidos", [])
        ya = {(x["liga"], x["local"], x["visita"]) for x in partidos}
        hoy_s = hoy.strftime("%Y-%m-%d")
        for x in previos:
            ini = x.get("inicio") or ""
            if x.get("fecha", "") >= hoy_s and ini > ahora.isoformat(timespec="minutes") and (x["liga"], x["local"], x["visita"]) not in ya:
                x["desactualizado"] = True  # viene de una corrida anterior: cuotas pueden haber cambiado
                x["valor"] = []
                partidos.append(x)
    except (OSError, ValueError, KeyError):
        pass
    partidos = [x for x in partidos if not x.get("inicio") or x["inicio"] > ahora.isoformat(timespec="minutes")]
    partidos.sort(key=lambda x: (x["fecha"], x.get("inicio") or ""))
    # Memoria de cuotas de Pinnacle: si esta corrida no pudo bajarlas (cupo del día), usa las últimas guardadas
    ruta_pin = os.path.join(SALIDA, "pinnacle_ultimo.json")
    try:
        with open(ruta_pin, encoding="utf-8") as fh:
            memoria = json.load(fh)
    except (OSError, ValueError):
        memoria = {}
    ahora_s = ahora.isoformat(timespec="minutes")
    for x in partidos:
        k = "|".join((x["liga"], x["local"], x["visita"]))
        if x.get("pinnacle") and not x.get("pinnacle_anterior"):
            memoria[k] = {"inicio": x.get("inicio"), "pinnacle": x["pinnacle"], "hora": ahora_s}
        elif not x.get("pinnacle") and k in memoria:
            x["pinnacle"] = memoria[k]["pinnacle"]
            x["pinnacle_anterior"] = memoria[k]["hora"]
    memoria = {k: v for k, v in memoria.items() if (v.get("inicio") or "9") > ahora_s}
    with open(ruta_pin, "w", encoding="utf-8") as fh:
        json.dump(memoria, fh, ensure_ascii=False)

    # Cuotas de BetPlay y errores de cuota contra Pinnacle
    errores = []
    try:
        errores = kambi.detectar(partidos, ahora)
    except Exception as e:  # noqa: BLE001 - nunca rompe la corrida
        print("  betplay: error", repr(e)[:200])
    with open(os.path.join(SALIDA, "errores.json"), "w", encoding="utf-8") as fh:
        json.dump({"actualizado": ahora.isoformat(timespec="minutes"), "umbral": kambi.EDGE_ERROR,
                   "picks": getattr(kambi.detectar, "picks", []), "errores": errores},
                  fh, ensure_ascii=False, indent=1)
    # Todos los partidos de BetPlay con estadísticas: córners, tarjetas, tiros, tiros a puerta, atajadas y faltas
    try:
        with open(os.path.join(SALIDA, "estadisticas.json"), encoding="utf-8") as fh:
            est_eq = json.load(fh).get("equipos", {})
        from . import espn
        est_eq, _ = espn.complementar(est_eq)
        cand, revisados = kambi.escanear_estadisticas(ahora, est_eq)
        with open(os.path.join(SALIDA, "mercados_stats.json"), "w", encoding="utf-8") as fh:
            json.dump({"actualizado": ahora.isoformat(timespec="minutes"), "revisados": revisados,
                       "nota": "SIN CALIBRAR: candidatos por estadísticas (casa/fuera, últimos 10). No son picks hasta probar el modelo contra resultados pasados.",
                       "candidatos": cand}, fh, ensure_ascii=False, indent=1)
    except Exception as e:  # noqa: BLE001
        print("  stats-betplay: error", repr(e)[:200])
    escalera = elegir_escalera(partidos, ahora.isoformat(timespec="minutes"))
    meta = {"actualizado": ahora.isoformat(timespec="minutes"), "edge_min": EDGE_MIN}
    with open(os.path.join(SALIDA, "hoy.json"), "w", encoding="utf-8") as fh:
        json.dump({**meta, "escalera": escalera, "partidos": partidos}, fh, ensure_ascii=False, indent=1)
    # Guarda la foto de hoy para calificarla cuando se jueguen los partidos
    with open(os.path.join(SALIDA, "predicciones", f"{hoy.strftime('%Y-%m-%d')}.json"), "w", encoding="utf-8") as fh:
        json.dump({**meta, "partidos": partidos}, fh, ensure_ascii=False)

    # para liquidar se suman los resultados de selecciones que trae API-Football (la base pública llega con días de atraso)
    res_liq = pd.concat([res, sel_api], ignore_index=True) if not sel_api.empty else res
    correr_libro(os.path.join(SALIDA, "apuestas_bot.json"), partidos, res_liq, ahora, errores=errores)
    vivo = calificar_en_vivo(res_liq)
    en_vivo = metricas(vivo) if not vivo.empty else {"n": 0}
    with open(os.path.join(SALIDA, "evaluacion.json"), "w", encoding="utf-8") as fh:
        json.dump({**meta, "en_vivo": en_vivo, "backtest_global": global_bt, "por_liga": evaluacion,
                   "corners_tarjetas": CALIB},
                  fh, ensure_ascii=False, indent=1, default=lambda o: None)
    with open(os.path.join(SALIDA, "fuerzas.json"), "w", encoding="utf-8") as fh:
        json.dump({**meta, "ligas": fuerzas}, fh, ensure_ascii=False, indent=1)
    print(f"Listo: {len(partidos)} partidos con probabilidades; récord en vivo: {en_vivo.get('n', 0)} partidos calificados.")


if __name__ == "__main__":
    main()
