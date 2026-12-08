# Calibración (generado por src/calibracion.py)

Picks liquidados con probabilidad: 60. Con menos de ~200 nada es concluyente; con menos de 20 en un grupo, solo es una pista.

| Grupo | n | Prometido | Real | Diferencia | Stakes | Balance | ROI |
|---|---|---|---|---|---|---|---|
| TOTAL | 60 | 60% | 58% | -2% | 42.5 | +3.57 | +8% |
| cuota 1.25-1.60 | 23 | 74% | 61% | -13% | 20.5 | -3.40 | -17% |
| cuota 1.60-2.20 | 26 | 60% | 58% | -2% | 16.0 | -0.08 | -0% |
| cuota 2.20+ | 11 | 34% | 55% | +20% | 6.0 | +7.05 | +118% |
| mercado: ambos marcan | 4 | 59% | 50% | -9% | 3.5 | -0.29 | -8% |
| mercado: córners menos | 8 | 65% | 25% | -40% | 6.0 | -4.09 | -68% |
| mercado: córners más | 9 | 67% | 67% | -0% | 5.0 | +0.19 | +4% |
| mercado: goles menos | 13 | 64% | 69% | +5% | 12.5 | +1.78 | +14% |
| mercado: goles más | 1 | 75% | 100% | +25% | 1.0 | +0.30 | +30% |
| mercado: otros | 2 | 56% | 50% | -6% | 1.0 | -0.03 | -3% |
| mercado: resultado | 10 | 47% | 60% | +13% | 6.5 | +5.33 | +82% |
| mercado: tarjetas menos | 7 | 63% | 71% | +9% | 4.0 | +0.52 | +13% |
| mercado: tarjetas más | 6 | 56% | 50% | -6% | 3.0 | -0.14 | -5% |

## Cómo usarlo
- Si un grupo con n ≥ 20 sale con 'Real' más de 8 puntos por debajo de 'Prometido', recorta esas probabilidades (o deja de recomendar ese mercado) y anótalo en notas_analista.md.
- Si sale por encima con n ≥ 20, el modelo es conservador ahí: puede pesar más que el mercado (65/35).
- Con n < 20, no cambies nada por esta tabla; úsala solo como alerta.
