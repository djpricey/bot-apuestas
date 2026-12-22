# Calibración (generado por src/calibracion.py)

Picks liquidados con probabilidad: 98. Con menos de ~200 nada es concluyente; con menos de 20 en un grupo, solo es una pista.

| Grupo | n | Prometido | Real | Diferencia | Stakes | Balance | ROI |
|---|---|---|---|---|---|---|---|
| TOTAL | 98 | 65% | 65% | +1% | 77.0 | +5.71 | +7% |
| cuota 1.25-1.60 | 59 | 74% | 73% | -1% | 54.0 | -0.27 | -0% |
| cuota 1.60-2.20 | 26 | 60% | 58% | -2% | 16.0 | -0.08 | -0% |
| cuota 2.20+ | 13 | 34% | 46% | +12% | 7.0 | +6.05 | +86% |
| mercado: ambos marcan | 4 | 59% | 50% | -9% | 3.5 | -0.29 | -8% |
| mercado: córners menos | 10 | 67% | 30% | -37% | 8.0 | -4.77 | -60% |
| mercado: córners más | 13 | 68% | 69% | +1% | 8.0 | +0.79 | +10% |
| mercado: goles menos | 25 | 69% | 80% | +11% | 24.5 | +4.20 | +17% |
| mercado: goles más | 8 | 74% | 75% | +1% | 8.0 | -0.15 | -2% |
| mercado: otros | 7 | 66% | 71% | +5% | 4.5 | +0.80 | +18% |
| mercado: resultado | 18 | 55% | 61% | +7% | 13.5 | +4.75 | +35% |
| mercado: tarjetas menos | 7 | 63% | 71% | +9% | 4.0 | +0.52 | +13% |
| mercado: tarjetas más | 6 | 56% | 50% | -6% | 3.0 | -0.14 | -5% |

## Cómo usarlo
- Si un grupo con n ≥ 20 sale con 'Real' más de 8 puntos por debajo de 'Prometido', recorta esas probabilidades (o deja de recomendar ese mercado) y anótalo en notas_analista.md.
- Si sale por encima con n ≥ 20, el modelo es conservador ahí: puede pesar más que el mercado (65/35).
- Con n < 20, no cambies nada por esta tabla; úsala solo como alerta.
