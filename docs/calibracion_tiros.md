# Calibración de remates, a puerta, faltas, atajadas, córners y tarjetas (ESPN)

Prueba hacia atrás: cada partido se predice solo con partidos anteriores (últimos 10 casa/fuera, mínimo 5).

| Mercado | n | Esperado medio | Real medio | Sesgo | Mejor factor de varianza | Calibración (prometido → real por tramo) |
|---|---|---|---|---|---|---|
| a_puerta local (línea 4.5) | 1391 | 4.41 | 4.36 | ×0.99 | 1.5 | 3%→7% (n181); 34%→42% (n265); 51%→52% (n647); 67%→67% (n289) |
| a_puerta total (línea 7.5) | 1391 | 7.94 | 7.86 | ×0.99 | 2.0 | 2%→5% (n165); 32%→48% (n105); 52%→64% (n567); 68%→74% (n544) |
| a_puerta visita (línea 3.5) | 1391 | 3.52 | 3.50 | ×0.99 | 1.8 | 2%→7% (n167); 33%→45% (n291); 50%→53% (n680); 67%→69% (n246) |
| amarillas local (línea 2.5) | 1391 | 1.93 | 2.04 | ×1.06 | 1.0 | 15%→22% (n180); 30%→33% (n815); 47%→38% (n363); 64%→55% (n33) |
| amarillas total (línea 4.5) | 1391 | 4.08 | 4.28 | ×1.05 | 1.0 | 15%→29% (n86); 32%→38% (n531); 49%→45% (n616); 66%→61% (n158) |
| amarillas visita (línea 2.5) | 1391 | 2.14 | 2.23 | ×1.04 | 1.0 | 15%→26% (n81); 31%→34% (n676); 48%→46% (n587); 64%→60% (n47) |
| atajadas local (línea 2.5) | 1391 | 2.45 | 2.44 | ×1.00 | 1.6 | 2%→4% (n162); 33%→41% (n354); 49%→51% (n706); 65%→54% (n168) |
| atajadas total (línea 5.5) | 1391 | 5.50 | 5.46 | ×0.99 | 1.8 | 2%→6% (n171); 33%→47% (n172); 51%→58% (n721); 65%→67% (n324) |
| atajadas visita (línea 3.5) | 1391 | 3.06 | 3.02 | ×0.99 | 1.6 | 4%→8% (n200); 32%→40% (n522); 48%→47% (n590); 64%→51% (n79) |
| corners local (línea 4.5) | 1391 | 4.90 | 4.82 | ×0.98 | 2.0 | 2%→5% (n170); 33%→40% (n160); 51%→55% (n610); 67%→68% (n430); 82%→67% (n21) |
| corners total (línea 8.5) | 1391 | 8.67 | 8.64 | ×1.00 | 2.0 | 3%→8% (n181); 32%→41% (n125); 52%→62% (n556); 67%→73% (n522) |
| corners visita (línea 3.5) | 1391 | 3.77 | 3.82 | ×1.01 | 2.0 | 1%→3% (n159); 33%→43% (n205); 51%→54% (n622); 67%→66% (n396) |
| faltas local (línea 10.5) | 1391 | 10.55 | 10.38 | ×0.98 | 2.3 | 3%→10% (n197); 33%→38% (n136); 51%→60% (n638); 68%→75% (n389); 84%→90% (n31) |
| faltas total (línea 20.5) | 1391 | 20.92 | 20.60 | ×0.98 | 2.6 | 3%→13% (n204); 31%→41% (n71); 52%→65% (n468); 69%→80% (n570); 85%→95% (n78) |
| faltas visita (línea 10.5) | 1391 | 10.37 | 10.22 | ×0.99 | 2.3 | 4%→12% (n205); 33%→38% (n161); 51%→55% (n617); 67%→79% (n404) |
| remates local (línea 13.5) | 1391 | 13.33 | 13.27 | ×1.00 | 2.6 | 3%→9% (n194); 33%→39% (n167); 51%→54% (n593); 68%→74% (n398); 85%→87% (n39) |
| remates total (línea 23.5) | 1391 | 23.95 | 23.86 | ×1.00 | 2.6 | 3%→13% (n196); 30%→37% (n59); 53%→67% (n352); 69%→78% (n709); 83%→91% (n75) |
| remates visita (línea 10.5) | 1391 | 10.62 | 10.59 | ×1.00 | 2.6 | 2%→6% (n174); 32%→46% (n173); 51%→57% (n581); 67%→70% (n434); 83%→93% (n29) |

## Cómo usarlo
- Multiplica el esperado por el 'Sesgo' del mercado y usa su 'Mejor factor de varianza' en la binomial negativa.
- Si la calibración por tramos sale con diferencias de más de 5 puntos, no apuestes ese mercado todavía.
- En copas europeas no uses estos promedios sin revisar el sesgo de liga (ver notas).
