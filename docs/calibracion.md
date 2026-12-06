# Calibración (generado por src/calibracion.py)

Picks liquidados con probabilidad: 50. Con menos de ~200 nada es concluyente; con menos de 20 en un grupo, solo es una pista.

| Grupo | n | Prometido | Real | Diferencia | Stakes | Balance | ROI |
|---|---|---|---|---|---|---|---|
| TOTAL | 50 | 59% | 58% | -1% | 34.5 | +4.07 | +12% |
| cuota 1.25-1.60 | 17 | 73% | 53% | -20% | 14.5 | -3.94 | -27% |
| cuota 1.60-2.20 | 22 | 60% | 64% | +3% | 14.0 | +0.95 | +7% |
| cuota 2.20+ | 11 | 34% | 55% | +20% | 6.0 | +7.05 | +118% |
| mercado: ambos marcan | 4 | 59% | 50% | -9% | 3.5 | -0.29 | -8% |
| mercado: córners menos | 6 | 67% | 33% | -34% | 5.0 | -3.09 | -62% |
| mercado: córners más | 9 | 67% | 67% | -0% | 5.0 | +0.19 | +4% |
| mercado: goles menos | 8 | 57% | 62% | +5% | 7.5 | +1.55 | +21% |
| mercado: resultado | 10 | 47% | 60% | +13% | 6.5 | +5.33 | +82% |
| mercado: tarjetas menos | 7 | 63% | 71% | +9% | 4.0 | +0.52 | +13% |
| mercado: tarjetas más | 6 | 56% | 50% | -6% | 3.0 | -0.14 | -5% |

## Cómo usarlo
- Si un grupo con n ≥ 20 sale con 'Real' más de 8 puntos por debajo de 'Prometido', recorta esas probabilidades (o deja de recomendar ese mercado) y anótalo en notas_analista.md.
- Si sale por encima con n ≥ 20, el modelo es conservador ahí: puede pesar más que el mercado (65/35).
- Con n < 20, no cambies nada por esta tabla; úsala solo como alerta.
