import sys, json
from src.espn import BASE, UA
import requests
fecha = sys.argv[1]
for slug in sys.argv[2].split(","):
    j = requests.get(f"{BASE}/{slug}/scoreboard?dates={fecha}", headers=UA, timeout=30).json()
    for ev in j.get("events", []):
        st = ev["status"]["type"]
        s = requests.get(f"{BASE}/{slug}/summary?event={ev['id']}", headers=UA, timeout=30).json()
        teams = s.get("boxscore", {}).get("teams", [])
        out = []
        for t in teams:
            d = {x["name"]: x.get("displayValue") for x in t.get("statistics", [])}
            out.append(f'{t["team"]["displayName"]}: rem {d.get("totalShots")} ap {d.get("shotsOnTarget")} cor {d.get("wonCorners")} am {d.get("yellowCards")} ro {d.get("redCards")}')
        comp = ev["competitions"][0]["competitors"]
        sc = " ".join(f'{c["team"]["displayName"]} {c.get("score")}' for c in comp)
        print(slug, "|", st.get("description"), "|", sc, "|", " ; ".join(out))
