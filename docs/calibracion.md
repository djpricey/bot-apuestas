# Calibración (generado por src/calibracion.py)

Picks liquidados con probabilidad: 42. Con menos de ~200 nada es concluyente; con menos de 20 en un grupo, solo es una pista.

| Grupo | n | Prometido | Real | Diferencia | Stakes | Balance | ROI |
|---|---|---|---|---|---|---|---|
| TOTAL | 42 | 57% | 57% | -0% | 28.0 | +5.14 | +18% |
| cuota 1.25-1.60 | 11 | 74% | 55% | -20% | 9.0 | -1.86 | -21% |
| cuota 1.60-2.20 | 20 | 61% | 60% | -1% | 13.0 | -0.05 | -0% |
| cuota 2.20+ | 11 | 34% | 55% | +20% | 6.0 | +7.05 | +118% |
| mercado: ambos marcan | 4 | 59% | 50% | -9% | 3.5 | -0.29 | -8% |
| mercado: córners menos | 6 | 67% | 33% | -34% | 5.0 | -3.09 | -62% |
| mercado: córners más | 8 | 69% | 62% | -6% | 4.5 | -0.38 | -8% |
| mercado: goles menos | 6 | 53% | 67% | +13% | 5.5 | +2.13 | +39% |
| mercado: resultado | 8 | 41% | 62% | +22% | 4.5 | +6.05 | +135% |
| mercado: tarjetas menos | 4 | 60% | 75% | +16% | 2.0 | +0.85 | +42% |
| mercado: tarjetas más | 6 | 56% | 50% | -6% | 3.0 | -0.14 | -5% |

## Cómo usarlo
- Si un grupo con n ≥ 20 sale con 'Real' más de 8 puntos por debajo de 'Prometido', recorta esas probabilidades (o deja de recomendar ese mercado) y anótalo en notas_analista.md.
- Si sale por encima con n ≥ 20, el modelo es conservador ahí: puede pesar más que el mercado (65/35).
- Con n < 20, no cambies nada por esta tabla; úsala solo como alerta.
