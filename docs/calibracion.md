# Calibración (generado por src/calibracion.py)

Picks liquidados con probabilidad: 66. Con menos de ~200 nada es concluyente; con menos de 20 en un grupo, solo es una pista.

| Grupo | n | Prometido | Real | Diferencia | Stakes | Balance | ROI |
|---|---|---|---|---|---|---|---|
| TOTAL | 66 | 62% | 62% | +0% | 48.5 | +5.30 | +11% |
| cuota 1.25-1.60 | 29 | 74% | 69% | -5% | 26.5 | -1.67 | -6% |
| cuota 1.60-2.20 | 26 | 60% | 58% | -2% | 16.0 | -0.08 | -0% |
| cuota 2.20+ | 11 | 34% | 55% | +20% | 6.0 | +7.05 | +118% |
| mercado: ambos marcan | 4 | 59% | 50% | -9% | 3.5 | -0.29 | -8% |
| mercado: córners menos | 8 | 65% | 25% | -40% | 6.0 | -4.09 | -68% |
| mercado: córners más | 9 | 67% | 67% | -0% | 5.0 | +0.19 | +4% |
| mercado: goles menos | 16 | 66% | 75% | +9% | 15.5 | +2.63 | +17% |
| mercado: goles más | 2 | 75% | 100% | +25% | 2.0 | +0.59 | +30% |
| mercado: otros | 2 | 56% | 50% | -6% | 1.0 | -0.03 | -3% |
| mercado: resultado | 12 | 52% | 67% | +15% | 8.5 | +5.92 | +70% |
| mercado: tarjetas menos | 7 | 63% | 71% | +9% | 4.0 | +0.52 | +13% |
| mercado: tarjetas más | 6 | 56% | 50% | -6% | 3.0 | -0.14 | -5% |

## Cómo usarlo
- Si un grupo con n ≥ 20 sale con 'Real' más de 8 puntos por debajo de 'Prometido', recorta esas probabilidades (o deja de recomendar ese mercado) y anótalo en notas_analista.md.
- Si sale por encima con n ≥ 20, el modelo es conservador ahí: puede pesar más que el mercado (65/35).
- Con n < 20, no cambies nada por esta tabla; úsala solo como alerta.
