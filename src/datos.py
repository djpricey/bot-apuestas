"""Descarga y normaliza resultados y próximos partidos."""
import io
import time
import pandas as pd
import requests

from .config import BASE, LIGAS_PRINCIPALES, LIGAS_EXTRA, LIGAS_ESTADISTICAS, TEMPORADAS

ALIAS = {
    "home": ["HomeTeam", "Home", "HT"],
    "away": ["AwayTeam", "Away", "AT"],
    "hg": ["FTHG", "HG"],
    "ag": ["FTAG", "AG"],
    # cuotas de cierre (preferidas) y de apertura. Sin Pinnacle: football-data avisa que sus cuotas PS*
    # están desactualizadas desde el 23-jul-2025 (daban "valor" falso en el backtest).
    "c1": ["AvgCH", "B365CH", "AvgH", "B365H"],
    "cx": ["AvgCD", "B365CD", "AvgD", "B365D"],
    "c2": ["AvgCA", "B365CA", "AvgA", "B365A"],
    "o25": ["AvgC>2.5", "Avg>2.5", "B365>2.5", "P>2.5"],
    "u25": ["AvgC<2.5", "Avg<2.5", "B365<2.5", "P<2.5"],
    # estadísticas del partido (para córners y tarjetas)
    "co_l": ["HC"], "co_v": ["AC"],
    "am_l": ["HY"], "am_v": ["AY"], "ro_l": ["HR"], "ro_v": ["AR"],
    "arbitro": ["Referee"],
    # tiros, tiros a puerta y faltas (para tiros, atajadas y tarjetas)
    "ti_l": ["HS"], "ti_v": ["AS"], "tp_l": ["HST"], "tp_v": ["AST"], "fa_l": ["HF"], "fa_v": ["AF"],
}


def _get(url, intentos=3):
    for i in range(intentos):
        try:
            r = requests.get(url, timeout=40, headers={"User-Agent": "bot-apuestas/1.0"})
            if r.status_code == 200 and len(r.content) > 50:
                return r.content
            print(f"  aviso: {url} respondió {r.status_code}")
            return None
        except requests.RequestException as e:
            print(f"  aviso: {url} falló ({e}); intento {i + 1}")
            time.sleep(3)
    return None


def _leer_csv(contenido):
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(contenido), encoding=enc, on_bad_lines="skip")
        except Exception:
            continue
    return pd.DataFrame()


# Cómo cuenta BetPlay/Kambi las tarjetas en "Total de tarjetas": amarilla = 1, roja directa = 1.
# (Si se confirma en el reglamento que la roja vale 2, cambiar solo VALOR_ROJA.)
VALOR_ROJA = 1


def contar_tarjetas(amarillas, rojas):
    """Única regla de conteo de tarjetas para todo el bot (sirve con números o con columnas de pandas)."""
    if hasattr(amarillas, "fillna"):
        return amarillas + VALOR_ROJA * rojas.fillna(0)
    return (amarillas or 0) + VALOR_ROJA * (rojas or 0)


def cobertura_cuotas(df):
    """Porcentaje de partidos con cuota 1X2 por liga (para ver en el log si se pierden cuotas)."""
    if df.empty or "c1" not in df.columns:
        return {}
    g = df.assign(_c=df[["c1", "cx", "c2"]].notna().all(axis=1)).groupby("liga")["_c"].mean()
    return {k: round(float(v) * 100) for k, v in g.items()}


def normalizar(df, liga):
    """Convierte cualquier CSV de football-data al formato interno."""
    if df.empty:
        return pd.DataFrame()
    out = pd.DataFrame(index=df.index)
    for col, opciones in ALIAS.items():
        # se rellena FILA POR FILA: si la primera columna existe pero viene vacía, se toma la siguiente
        val = None
        for o in opciones:
            if o in df.columns:
                v = df[o]
                if col not in ("home", "away", "arbitro"):
                    v = pd.to_numeric(v, errors="coerce")
                val = v if val is None else val.combine_first(v)
        out[col] = val if val is not None else pd.NA
    out["fecha"] = pd.to_datetime(df.get("Date"), dayfirst=True, errors="coerce")
    out["hora"] = df["Time"] if "Time" in df.columns else ""
    out["liga"] = liga
    out = out.dropna(subset=["home", "away", "fecha"])
    for c in ["hg", "ag", "c1", "cx", "c2", "o25", "u25", "co_l", "co_v", "am_l", "am_v", "ro_l", "ro_v",
              "ti_l", "ti_v", "tp_l", "tp_v", "fa_l", "fa_v"]:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    out["tj_l"] = contar_tarjetas(out["am_l"], out["ro_l"])
    out["tj_v"] = contar_tarjetas(out["am_v"], out["ro_v"])
    out["arbitro"] = out["arbitro"].where(out["arbitro"].notna(), None)
    out["home"] = out["home"].astype(str).str.strip()
    out["away"] = out["away"].astype(str).str.strip()
    return out.reset_index(drop=True)


def descargar_resultados():
    partes = []
    for cod, nombre in LIGAS_PRINCIPALES.items():
        for t in TEMPORADAS:
            c = _get(f"{BASE}/mmz4281/{t}/{cod}.csv")
            if c:
                partes.append(normalizar(_leer_csv(c), nombre))
    for cod, nombre in LIGAS_EXTRA.items():
        c = _get(f"{BASE}/new/{cod}.csv")
        if c:
            partes.append(normalizar(_leer_csv(c), nombre))
    if not partes:
        return pd.DataFrame()
    df = pd.concat(partes, ignore_index=True)
    jugados = df.dropna(subset=["hg", "ag"])
    return jugados.drop_duplicates(subset=["liga", "fecha", "home", "away"]).sort_values("fecha").reset_index(drop=True)


def descargar_proximos():
    """Próximos partidos con cuotas (archivos de fixtures de football-data)."""
    partes = []
    c = _get(f"{BASE}/fixtures.csv")
    if c:
        raw = _leer_csv(c)
        print(f"  fixtures.csv: {len(raw)} filas; columnas: {list(raw.columns)[:12]}")
        if "Date" in raw.columns:
            print(f"  fechas: {raw['Date'].head(3).tolist()} ... {raw['Date'].tail(2).tolist()}")
        if "Div" in raw.columns:
            for cod, nombre in LIGAS_PRINCIPALES.items():
                partes.append(normalizar(raw[raw["Div"] == cod], nombre))
    c = _get(f"{BASE}/new_league_fixtures.csv")
    if c:
        raw = _leer_csv(c)
        print(f"  new_league_fixtures.csv: {len(raw)} filas; columnas: {list(raw.columns)[:12]}")
        if "Country" in raw.columns:
            print(f"  países: {raw['Country'].value_counts().head(8).to_dict()}")
        if "Country" in raw.columns:
            mapa = {"Argentina": "Argentina", "Brazil": "Brasil", "Mexico": "México", "USA": "MLS"}
            for pais, nombre in mapa.items():
                partes.append(normalizar(raw[raw["Country"] == pais], nombre))
    partes = [x for x in partes if not x.empty and "fecha" in x.columns]
    if not partes:  # fixtures.csv viejo o sin partidos de nuestras ligas: sin esto la corrida se caía (KeyError 'fecha')
        return pd.DataFrame()
    return pd.concat(partes, ignore_index=True).sort_values("fecha").reset_index(drop=True)


URL_SELECCIONES = "https://raw.githubusercontent.com/martj42/international_results/master/results.csv"
PESO_TORNEO = {"Friendly": 0.6}


def descargar_selecciones():
    """Resultados y partidos programados de selecciones (datos de martj42, se actualizan cada mes)."""
    c = _get(URL_SELECCIONES)
    if not c:
        return pd.DataFrame(), pd.DataFrame()
    raw = _leer_csv(c)
    out = pd.DataFrame({
        "fecha": pd.to_datetime(raw["date"], errors="coerce"),
        "home": raw["home_team"].astype(str).str.strip(),
        "away": raw["away_team"].astype(str).str.strip(),
        "hg": pd.to_numeric(raw["home_score"], errors="coerce"),
        "ag": pd.to_numeric(raw["away_score"], errors="coerce"),
        "neutral": raw["neutral"].astype(str).str.upper().eq("TRUE"),
        "torneo": raw["tournament"].astype(str),
    })
    out["peso"] = out["torneo"].map(PESO_TORNEO).fillna(1.0)
    out["liga"] = "Selecciones"
    out["hora"] = ""
    for col in ["c1", "cx", "c2", "o25", "u25"]:
        out[col] = pd.NA
    out = out.dropna(subset=["fecha"])
    jugados = out.dropna(subset=["hg", "ag"]).reset_index(drop=True)
    programados = out[out["hg"].isna()].reset_index(drop=True)
    print(f"  selecciones: {len(jugados)} resultados (último {jugados['fecha'].max().date() if len(jugados) else '-'}), {len(programados)} programados")
    return jugados, programados


def leer_manual(ruta):
    """Partidos de selecciones agregados a mano (fecha,local,visita,neutral,torneo,hg,ag)."""
    try:
        m = pd.read_csv(ruta)
    except FileNotFoundError:
        return pd.DataFrame(), pd.DataFrame()
    out = pd.DataFrame({
        "fecha": pd.to_datetime(m["fecha"], errors="coerce"), "home": m["local"].astype(str).str.strip(),
        "away": m["visita"].astype(str).str.strip(), "hg": pd.to_numeric(m.get("hg"), errors="coerce"),
        "ag": pd.to_numeric(m.get("ag"), errors="coerce"),
        "neutral": m["neutral"].astype(str).str.upper().isin(["TRUE", "1", "SI", "SÍ"]),
        "torneo": m.get("torneo", "").astype(str), "hora": m.get("hora", "").astype(str)})
    out["peso"] = out["torneo"].map(PESO_TORNEO).fillna(1.0)
    out["liga"] = "Selecciones"
    for col in ["c1", "cx", "c2", "o25", "u25"]:
        out[col] = pd.to_numeric(m[col], errors="coerce") if col in m.columns else pd.NA
    return out.dropna(subset=["hg", "ag"]).reset_index(drop=True), out[out["hg"].isna()].reset_index(drop=True)


def descargar_estadisticas():
    """Segundas divisiones y ligas extra con tiros/córners/tarjetas: solo para estadísticas, no para el modelo de goles."""
    partes = []
    for cod, nombre in LIGAS_ESTADISTICAS.items():
        for t in TEMPORADAS[-2:]:
            c = _get(f"{BASE}/mmz4281/{t}/{cod}.csv")
            if c:
                partes.append(normalizar(_leer_csv(c), nombre))
    if not partes:
        return pd.DataFrame()
    df = pd.concat(partes, ignore_index=True).dropna(subset=["hg", "ag"])
    return df.drop_duplicates(subset=["liga", "fecha", "home", "away"]).sort_values("fecha").reset_index(drop=True)
