"""Prueba 2: ESPN (API pública) y Understat (endpoint nuevo)."""
import json, requests
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
      "X-Requested-With": "XMLHttpRequest"}
def espn(liga, fecha):
    u = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/scoreboard?dates={fecha}"
    r = requests.get(u, headers=UA, timeout=40); j = r.json()
    evs = j.get("events", [])
    print(liga, fecha, "status", r.status_code, "partidos", len(evs))
    for ev in evs[:2]:
        s = requests.get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/summary?event={ev['id']}", headers=UA, timeout=40).json()
        for t in s.get("boxscore", {}).get("teams", []):
            st = {x["name"]: x.get("displayValue") for x in t.get("statistics", [])}
            print("   ", t["team"]["displayName"], {k: st.get(k) for k in ("totalShots", "shotsOnTarget", "wonCorners", "foulsCommitted", "yellowCards", "redCards", "saves", "possessionPct")})
for liga, f in [("eng.1", "20261129"), ("col.1", "20261127"), ("esp.1", "20261129"), ("bra.1", "20261129"), ("mex.1", "20261129"), ("sco.1", "20261129")]:
    try: espn(liga, f)
    except Exception as e: print(liga, "error", repr(e)[:150])
print("== Understat nuevo")
for u in ["https://understat.com/getLeagueData/EPL/2026", "https://understat.com/getLeagueData/EPL/2025"]:
    try:
        r = requests.get(u, headers={**UA, "Referer": "https://understat.com/league/EPL"}, timeout=40)
        print(u, r.status_code, len(r.text), r.text[:150].replace("\n", " "))
    except Exception as e: print(u, "error", repr(e)[:150])
