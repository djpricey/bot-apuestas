"""Partidos próximos sacados de la lista de BetPlay (Kambi).

Desde el 11-dic-2026 API-Football tiene la cuenta suspendida y el fixtures.csv de football-data
viene sin partidos futuros, así que el bot se quedaba sin lista de partidos (hoy.json vacío).
BetPlay sí publica todos los partidos del día: aquí se convierten al formato interno del bot
(liga, fecha, hora, home, away) con los nombres de equipo que usa el modelo.
"""
from datetime import datetime, timedelta, timezone

import pandas as pd

from . import oddspapi

# Nombres en español de BetPlay que no se parecen al de football-data
ALIAS_BP = {
    "napoles": "Napoli", "bolonia": "Bologna", "milan": "Milan", "ac milan": "Milan", "inter milan": "Inter",
    "inter de milan": "Inter", "internazionale": "Inter", "genova": "Genoa", "turin": "Torino", "florencia": "Fiorentina",
    "hamburgo": "Hamburg", "bayern munich": "Bayern Munich", "colonia": "FC Koln", "1 koln": "FC Koln",
    "borussia monchengladbach": "M'gladbach", "monchengladbach": "M'gladbach", "eintracht frankfurt": "Ein Frankfurt",
    "standard lieja": "Standard", "brujas": "Club Brugge", "marsella": "Marseille", "niza": "Nice",
    "paris saint germain": "Paris SG", "psg": "Paris SG", "sporting lisboa": "Sp Lisbon", "sporting cp": "Sp Lisbon",
    "oporto": "Porto", "sporting braga": "Sp Braga", "braga": "Sp Braga", "atletico madrid": "Ath Madrid",
    "athletic bilbao": "Ath Bilbao", "athletic club": "Ath Bilbao", "real sociedad": "Sociedad", "real betis": "Betis",
    "celta vigo": "Celta", "rayo vallecano": "Vallecano", "espanyol": "Espanol", "deportivo coruna": "La Coruna", "deportivo la coruna": "La Coruna",
    "racing santander": "Santander", "manchester city": "Man City", "manchester united": "Man United",
    "nottingham forest": "Nott'm Forest", "wolverhampton": "Wolves", "wolverhampton wanderers": "Wolves",
    "tottenham hotspur": "Tottenham", "sheffield wednesday": "Sheffield Weds", "queens park rangers": "QPR",
}


def _alias(nombre):
    return ALIAS_BP.get(oddspapi._norm(nombre))


def emparejar_equipo(nombre, equipos, umbral=0.72):
    """Nombre del bot para un equipo de BetPlay, o None si no hay uno claro."""
    a = _alias(nombre)
    if a and a in equipos:
        return a
    puntos = sorted(((oddspapi.parecido(nombre, e), e) for e in equipos), reverse=True)
    if not puntos or puntos[0][0] < umbral:
        return None
    # si dos equipos se parecen casi igual (p. ej. "Sheffield United" y "Sheffield Weds"), no se adivina
    if len(puntos) > 1 and puntos[1][0] >= puntos[0][0] - 0.03 and puntos[0][0] < 1.0:
        return None
    return puntos[0][1]


def proximos(lista_bp, res, ahora, dias=2):
    """DataFrame con los partidos de BetPlay de las ligas que modela el bot en los próximos `dias` días."""
    if not lista_bp or res is None or res.empty:
        return pd.DataFrame()
    desde = (pd.Timestamp(ahora).tz_convert("UTC") - pd.Timedelta(days=400)).tz_localize(None)
    recientes = res[res["fecha"] >= desde]
    equipos = {l: set(g["home"]) | set(g["away"]) for l, g in recientes.groupby("liga")}
    lim = datetime.now(timezone.utc) + timedelta(days=dias)
    filas, sin_par = [], []
    for ev in lista_bp:
        liga = oddspapi.liga_de_betplay(ev)
        if not liga or liga not in equipos or not ev.get("inicio") or not ev.get("local") or not ev.get("visita"):
            continue
        ini = datetime.fromisoformat(ev["inicio"].replace("Z", "+00:00"))
        if ini > lim or ini < datetime.now(timezone.utc) - timedelta(hours=3):
            continue
        h = emparejar_equipo(ev["local"], equipos[liga])
        a = emparejar_equipo(ev["visita"], equipos[liga])
        if not h or not a or h == a:
            sin_par.append(f"{ev['local']} - {ev['visita']} ({liga})")
            continue
        filas.append({"liga": liga, "fecha": pd.Timestamp(ini.date()), "hora": ini.strftime("%H:%M"), "tz": "UTC",
                      "home": h, "away": a, "neutral": False, "fuente_lista": "BetPlay",
                      "c1": float("nan"), "cx": float("nan"), "c2": float("nan"), "o25": float("nan"), "u25": float("nan"),
                      "arbitro": None})
    if sin_par:
        print(f"  BetPlay → bot: {len(sin_par)} partidos sin emparejar nombres: {sin_par[:12]}")
    df = pd.DataFrame(filas)
    if not df.empty:
        df = df.drop_duplicates(subset=["liga", "fecha", "home", "away"])
    print(f"  BetPlay → bot: {len(df)} partidos de ligas del modelo en {dias} días")
    return df
