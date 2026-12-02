import requests, json
from src.espn import BASE, UA
def ver(url):
    try:
        r = requests.get(url, headers=UA, timeout=30)
        j = r.json() if r.status_code == 200 else {}
        evs = j.get("events", [])
        return r.status_code, len(evs), [e["id"] for e in evs[:1]]
    except Exception as e:
        return repr(e)[:150], 0, []
for q in ["dates=20261101-20261130&limit=900", "dates=20261101-20261130", "dates=20261129", "dates=20260801-20260830&limit=900"]:
    print("eng.1", q, ver(f"{BASE}/eng.1/scoreboard?{q}"))
for s in ["col.1","chi.1","ecu.1","per.1","uru.1","par.1","bol.1","ven.1","conmebol.libertadores","conmebol.sudamericana","col.2","bra.2","arg.2","mex.2","usa.usl.1","crc.1","gua.1","hon.1","concacaf.champions"]:
    st, n, ids = ver(f"{BASE}/{s}/scoreboard?dates=20261122")
    if not ids: st, n, ids = ver(f"{BASE}/{s}/scoreboard?dates=20261108")
    det = ""
    if ids:
        j = requests.get(f"{BASE}/{s}/summary?event={ids[0]}", headers=UA, timeout=30).json()
        tms = j.get("boxscore", {}).get("teams", [])
        det = [x["name"] for x in (tms[0].get("statistics", []) if tms else [])][:6]
    print(s, st, n, det)
