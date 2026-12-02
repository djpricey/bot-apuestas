"""Prueba de fuentes de remates (no imprime claves). Gasta ~4 consultas de API-Football."""
import os, json, re, requests
K = os.environ.get("API_FOOTBALL_KEY", "")
B = "https://v3.football.api-sports.io"
H = {"x-apisports-key": K}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

def af(path, **p):
    try:
        r = requests.get(B + path, headers=H, params=p, timeout=40); j = r.json()
        return r.status_code, j.get("errors"), j.get("response")
    except Exception as e:
        return None, repr(e)[:150], None

print("== API-Football")
c, e, s = af("/status"); print("status", c, e, json.dumps((s or {}).get("subscription") if isinstance(s, dict) else s)[:200], json.dumps((s or {}).get("requests") if isinstance(s, dict) else "")[:120])
c, e, fx = af("/fixtures", league=39, season=2026, last=3)
print("premier 2026 ultimos:", c, e, [(f["fixture"]["id"], f["teams"]["home"]["name"], f["teams"]["away"]["name"], f["goals"]) for f in (fx or [])])
if not fx:
    c, e, fx = af("/fixtures", league=39, season=2025, last=2); print("premier 2025:", c, e, len(fx or []))
if fx:
    fid = fx[0]["fixture"]["id"]
    c, e, st = af("/fixtures/statistics", fixture=fid)
    for t in st or []:
        print("  ", t["team"]["name"], {x["type"]: x["value"] for x in t["statistics"] if x["type"] in ("Total Shots", "Shots on Goal", "Corner Kicks", "Fouls", "Yellow Cards", "Goalkeeper Saves")})
    print("  errores:", e)
c, e, fx = af("/fixtures", league=239, season=2026, last=2)
print("colombia 2026:", c, e, [(f["fixture"]["id"], f["teams"]["home"]["name"], f["teams"]["away"]["name"]) for f in (fx or [])])

print("== Understat")
try:
    r = requests.get("https://understat.com/league/EPL/2026", headers=UA, timeout=40)
    print("status", r.status_code, "len", len(r.text), "datesData" in r.text)
    m = re.search(r"datesData\s*=\s*JSON\.parse\('(.+?)'\)", r.text)
    if m:
        d = json.loads(m.group(1).encode().decode("unicode_escape"))
        jug = [x for x in d if x.get("isResult")]
        print("  partidos jugados:", len(jug), jug[-1]["h"]["title"], jug[-1]["a"]["title"], jug[-1]["id"])
        mr = requests.get(f"https://understat.com/match/{jug[-1]['id']}", headers=UA, timeout=40)
        mm = re.search(r"shotsData\s*=\s*JSON\.parse\('(.+?)'\)", mr.text)
        if mm:
            sd = json.loads(mm.group(1).encode().decode("unicode_escape"))
            print("  remates h/a:", len(sd["h"]), len(sd["a"]), "a puerta h/a:", sum(1 for s in sd["h"] if s["result"] in ("SavedShot", "Goal")), sum(1 for s in sd["a"] if s["result"] in ("SavedShot", "Goal")))
except Exception as ex:
    print("understat error", repr(ex)[:200])

print("== FotMob")
for url in ["https://www.fotmob.com/api/leagues?id=47", "https://www.fotmob.com/api/data/leagues?id=47"]:
    try:
        r = requests.get(url, headers=UA, timeout=40); print(url, r.status_code, len(r.text), r.text[:120].replace("\n", " "))
    except Exception as ex:
        print(url, "error", repr(ex)[:150])

print("== FBref")
try:
    r = requests.get("https://fbref.com/en/comps/9/Premier-League-Stats", headers=UA, timeout=40); print("status", r.status_code, len(r.text), "cloudflare" in r.text.lower())
except Exception as ex:
    print("fbref error", repr(ex)[:150])
