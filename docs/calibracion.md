# Calibración (generado por src/calibracion.py)

Picks liquidados con probabilidad: 55. Con menos de ~200 nada es concluyente; con menos de 20 en un grupo, solo es una pista.

| Grupo | n | Prometido | Real | Diferencia | Stakes | Balance | ROI |
|---|---|---|---|---|---|---|---|
| TOTAL | 55 | 60% | 60% | +0% | 38.5 | +4.95 | +13% |
| cuota 1.25-1.60 | 20 | 74% | 60% | -14% | 17.5 | -3.02 | -17% |
| cuota 1.60-2.20 | 24 | 60% | 62% | +3% | 15.0 | +0.92 | +6% |
| cuota 2.20+ | 11 | 34% | 55% | +20% | 6.0 | +7.05 | +118% |
| mercado: ambos marcan | 4 | 59% | 50% | -9% | 3.5 | -0.29 | -8% |
| mercado: córners menos | 7 | 65% | 29% | -37% | 5.5 | -3.59 | -65% |
| mercado: córners más | 9 | 67% | 67% | -0% | 5.0 | +0.19 | +4% |
| mercado: goles menos | 11 | 62% | 73% | +10% | 10.5 | +2.46 | +23% |
| mercado: otros | 1 | 55% | 100% | +45% | 0.5 | +0.47 | +94% |
| mercado: resultado | 10 | 47% | 60% | +13% | 6.5 | +5.33 | +82% |
| mercado: tarjetas menos | 7 | 63% | 71% | +9% | 4.0 | +0.52 | +13% |
| mercado: tarjetas más | 6 | 56% | 50% | -6% | 3.0 | -0.14 | -5% |

## Cómo usarlo
- Si un grupo con n ≥ 20 sale con 'Real' más de 8 puntos por debajo de 'Prometido', recorta esas probabilidades (o deja de recomendar ese mercado) y anótalo en notas_analista.md.
- Si sale por encima con n ≥ 20, el modelo es conservador ahí: puede pesar más que el mercado (65/35).
- Con n < 20, no cambies nada por esta tabla; úsala solo como alerta.
