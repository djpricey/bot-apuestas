"""Corre el escáner de estadísticas (córners, tarjetas, tiros, a puerta, faltas, atajadas) para las próximas horas."""
import json, sys
from datetime import datetime, timezone
from . import kambi, espn
horas = int(sys.argv[1]) if len(sys.argv) > 1 else 10
est = json.load(open("docs/data/estadisticas.json", encoding="utf-8")).get("equipos", {})
est, _ = espn.complementar(est)
cand, n = kambi.escanear_estadisticas(datetime.now(timezone.utc), est, horas=horas, ev_min=0.0)
for c in sorted(cand, key=lambda x: (x["inicio"], x["partido"])):
    print(f'{c["inicio"]} | {c["partido"]} | {c["mercado"]} | {c["seleccion"]} @{c["cuota"]} | esperado {c["esperado"]} | prob {c["prob"]:.0%} | ventaja {c["ventaja"]:+.0%}')
