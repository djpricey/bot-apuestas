# >>> PLAN DE MEJORAS (22-DIC, aprobado por el usuario: "arranca con todo") · MANDA SOBRE TODAS LAS REGLAS DE ABAJO <<<
Origen: revisión externa del bot (docs: margen de BetPlay por mercado, prueba de rachas con 6.206 partidos, récord con IC).
Hallazgos que obligan: (a) BetPlay cobra ~6 % en 1X2, 7 % en goles, 8–8.5 % en ambos marcan y goles por equipo, 9–9.5 % en córners/tarjetas/empate no apuesta y 11–11.5 % en remates y tiros a puerta; (b) la racha "7 de 8" casi no predice: aporta 0 puntos en goles, 1 en córners, ~3 en amarillas y ~5 en remates sobre el promedio de la liga; (c) 40 de 98 picks tenían cuota mínima por debajo del equilibrio (pierden por diseño); (d) "menos córners" 3 de 10.

P1. **CÓMO SE CALCULA LA PROBABILIDAD (src/probabilidad.py; reemplaza "+5 sobre Pinnacle", "EV ≥ −5 %" y las rachas crudas).**
   - Base = mercado sin margen con método POTENCIA (Pinnacle si existe; si no, BetPlay). Nunca el método proporcional en cuotas de más de 3.
   - Racha encogida: p = (aciertos + K·promedio_liga)/(n + K), K: remates/a puerta/amarillas 30, córners 60, goles 120. "15 de 16" en remates con liga al 72 % = 80 %, no 94 %.
   - Final = base + w·(racha encogida − promedio liga), w: goles 0, córners 0.1, amarillas 0.25, remates/a puerta 0.4; tope ±4 puntos. El análisis cualitativo (bajas, rotación, motivación) puede MOVER la base solo con un dato concreto escrito, y nunca más de 4 puntos en total.
   - Cada pick publica TRES números: prob, equilibrio (1/cuota) y diferencia (prob − equilibrio). Usa tres_numeros().
P2. **DOS GRUPOS EN EL REPORTE (data.json): `con_ventaja`, `del_dia` y `seguimiento`** (las llaves viejas mas_probables/valor ya no se usan en reportes nuevos; la página lee las dos).
   - `con_ventaja`: EV ≥ 4 % con la probabilidad de P1. Puede quedar vacío; está bien. Stake 0.5–1.
   - `del_dia`: 1 a 3 picks, los más probables, para que siempre haya algo. Decir "sin ventaja" y cuánto cuesta (EV negativo). Stake 0.5.
   - `seguimiento` (sin plata, stake 0): remates y tiros a puerta, y "menos córners" TOTALES, hasta tener 100 con cuota de cierre cada uno.
   - **Suspendido:** "menos córners" de UN equipo (1 de 6). No se publica ni como escalón.
P3. **ESCALERA:** el escalón sale del grupo con_ventaja si hay algo en 1.35–1.60; si no, del del_dia y se dice "escalón sin ventaja". Publicar en `escalera`: prob, equilibrio, diferencia y `prob_completar_5` (prob^5) e `prob_completar_10`. Nada de córners ni remates como escalón mientras estén en seguimiento.
P4. **"LO QUE LO PUEDE TUMBAR" SE ESCRIBE ANTES DE LA PROBABILIDAD.** Si ese guion es el más probable del partido (favorito que encierra al rival, final caliente, rotación), el pick no sale.
P5. **REGISTRO PARA LA CUOTA DE CIERRE (obligatorio en cada corrida):** escribe docs/data/picks_entrada/AAAA-MM-DD.json con TODOS los picks publicados (con_ventaja, del_dia, seguimiento, escalones y patas de la soñadora) con el formato de src/cierre.py: id, fecha, inicio (ISO con -05:00), partido, local, visita, betplay_id (de hoy.json → betplay.id), grupo, mercado_en (englishLabel de Kambi: "Total Corners", "Total Goals", "Full Time", "Double Chance", "Draw No Bet", "Both Teams To Score", "Total Goals by X", "Total Cards", "Total Shots (Settled using Opta data)"...), tipo (OT_OVER/OT_UNDER/OT_ONE/OT_CROSS/OT_TWO/OT_ONE_OR_CROSS/OT_CROSS_OR_TWO/OT_YES/OT_NO), linea, seleccion, cuota_publicada, prob_publicada, publicado. Haz commit y push. El flujo cierre.yml (cada 30 min) guarda la cuota de cierre y arma docs/data/clv_resumen.json. **NO edites picks_registro.json a mano.**
P6. **LECTURA DEL CIERRE (cada noche, en avisos):** ev_cierre = cuota_publicada × prob_cierre − 1 por grupo y mercado (clv_resumen.json). Si un mercado lleva 100 picks con ev_cierre claramente bajo cero (IC 95 % entero bajo 0), ese mercado sale. Si un mercado de seguimiento llega a 100 con IC sobre 0, vuelve a picks con plata.
P7. **Reglas nuevas solo con 20 casos o más.** No agregar reglas por un solo partido perdido.
P8. **Precio:** cuando el pick sea bueno pero la cuota quede justa, sugerir revisar el mismo mercado en otra casa autorizada por Coljuegos (Wplay, Rushbet, Codere, etc.): 1.45 en vez de 1.38 baja el equilibrio de 72.5 % a 69 %. Es decisión del usuario.
P9. **Escalera, soñadora y combinadas: sin cambio de forma**, pero siempre con su probabilidad real y su equilibrio. Las patas de combinadas se calculan con P1.
# >>> FIN PLAN DE MEJORAS <<<

# >>> REGLAS VIGENTES DESDE EL 4-DIC (mandan sobre todo lo anterior que las contradiga) <<<
Pedido del usuario: "un bot de apuestas que pasa días sin apostar no sirve". Volvemos a tener picks TODOS los días, sin inventar datos.
1. **Más probables: todos los días, hasta 3** (mínimo 1 si existe algo razonable). Prob calibrada ≥ 68 %, EV ≥ −5 %, cuota ≥ 1.25, partidos distintos. Marcarlos como "de confianza", no "de valor". Stake 1.
2. **De valor: EV ≥ 4 %.** El revisor SOLO puede tumbar un pick con un dato concreto en contra (baja, racha que contradice, media inflada por un partido raro) y debe escribirlo. "Me da duda" no basta. Si lo tumba, va a la sombra de picks.
3. **Sombra de picks:** todo candidato de valor o de confianza que se descarte se anota en `docs/picks_sombra.csv` (fecha, partido, selección, cuota, prob, motivo, resultado). Se liquida cada noche y se resume cada semana: si los descartados ganan más de lo prometido, aflojamos.
4. **Soñadora por ventanas:** una de **viernes a domingo** (se publica el viernes; puede llevar partidos de vie, sáb y dom) y otra de **martes a jueves** (se publica el martes). Si al publicarla aún no estaban analizados todos los días, la corrida siguiente puede sumar una "soñadora B" con los días que faltan. Reglas: 6 a 9 selecciones de partidos distintos, cada una con análisis detrás (prob ≥ 50 %, cuota por selección hasta ~2.0, preferir patas donde el modelo le gana al mercado), cuota total 15–100, stake "monedas" (0.25–0.5). Mostrar la probabilidad real total y decir que casi siempre se pierde.
5. **Errores de cuota de la casa: SIEMPRE en el reporte**, en un aviso propio con los 3–5 mejores (BetPlay paga más que Pinnacle sin margen). Si un error es "respaldado" por el análisis y tiene ventaja ≥ 5 %, puede ir como pick de valor. Si no hubo Pinnacle ese día, dilo.
6. Escalera: reglas del RETO 2 (abajo) + varios escalones por día si caben. Retos 3 y 4 perdidos el 6-dic. Reto 5 (`retos/r1796690000000`) perdido el 9-dic en el escalón 5 (Liverpool DNB, 1-2). Reto 6 (`retos/r1796918400000`) perdido el 11-dic en el escalón 4 (Elche–Sevilla más de 1.5, 0-0). SIN RETO ACTIVO (12-dic): se propuso escalón A de un reto 7 de 20 mil (Paderborn–Elversberg menos de 4.5 tarjetas).
7. **Sin Pinnacle (lección 4-dic):** un pick de confianza o una pata de soñadora NO puede salir solo de "BetPlay sin margen". Necesita una segunda fuente a favor (modelo ESPN, rachas casa/fuera, o bet365/previas) que dé igual o más. El 4-dic se perdieron 3 de 3 así (Alavés tarjetas, Roma DNB, Al Nassr ambos marcan con Qadsiah 1 tiro a puerta).
8. **Corrida adelantada:** si al empezar ya existe en data.json el reporte del día marcado `"adelantado": true`, NO lo rehagas: solo liquida lo pendiente del día anterior, re-chequea cuotas de BetPlay de los picks y escalones (si alguno quedó fuera de su cuota mínima, márcalo en avisos y propone reemplazo) y actualiza `actualizado`.
9. **Revisión de la escalera hecha (7-dic):** escalones jugados/propuestos + confianza 1.25–1.60: 26 de 39 (67 %) vs ~75 % prometido; escalera sombra 25 de 30 (83 %); todo junto 51 de 69 (74 %). Lo que falla: 'menos de 3.5 goles' al ~75 % (6 perdidos de 16) y córners/tarjetas. REGLA DESDE EL 7-DIC: ningún escalón de 'menos de 3.5 goles' con Pinnacle < 80 %; el escalón sale de goles por equipo, doble oportunidad, menos de 4.5 u otros con Pinnacle ≥ 74 %. Revisar otra vez con n ≥ 60 de escalones propios. Reto 4 perdido el 6-dic (Vancouver). Sin reto activo: proponer escalón A con 20 mil sugeridos.
10. **La escalera NO es solo de goles (6-dic, el usuario lo aclaró: nunca se dijo eso).** Revisa en CADA partido todos los mercados para el escalón: córners (totales y por equipo), tarjetas, remates, tiros a puerta, goles por equipo, doble oportunidad, empate no apuesta, 1X2. Elige el de mayor probabilidad real con cuota 1.25–1.60, sin preferir goles.
   - Córners/remates/tiros a puerta sin Pinnacle cuentan como "dos fuentes" si: modelo calibrado ESPN ≥ 78 % Y rachas casa/fuera de los dos equipos lo cumplen en ≥ 7 de 10 (o BetPlay sin margen ≥ 70 %).
   - Tarjetas: solo con árbitro conocido y su promedio a favor, y nunca en derbi/clásico/partido decisivo.
   - Para variar el riesgo: si el día tiene 2–3 escalones, que no sean todos del mismo tipo de mercado.
   - Cuando un menos de 3.5 está justo en 75 %, compáralo con su versión más segura (menos de 4.5, doble oportunidad) y con la mejor opción de córners; quédate con la mejor relación prob/cuota.
   - Escribe la condición de alineación del escalón ("solo si juega X / si no rota").
11. **Escalón de cuota alta (6-dic, pedido del usuario):** además del rango 1.25–1.60, se permite un escalón con cuota hasta 1.90 SOLO si es un error de precio: Pinnacle (o, sin Pinnacle, bet365 + rachas) da ≥ 72 % y BetPlay paga por encima de lo justo. Revisa siempre errores.json para esto. NO se permite cuota alta solo porque el análisis propio lo ve "seguro" y el mercado no (diferencias > 15 puntos con el mercado casi siempre son datos que no vemos: rotaciones, bajas, motivación). Prioridad del día: el escalón con mejor probabilidad; si hay uno de cuota alta que cumple, muéstralo como opción B o C.
12. **PROHIBIDO escribir "sin datos" (8-dic, el usuario tiene razón: todo está publicado).** Antes de descartar un partido por falta de datos, búscalos en la web y cítalos: tabla actual y qué se juega cada uno, últimos 5 resultados en casa/fuera, goles a favor/en contra, bajas, árbitro. Fuentes rápidas: ESPN, FotMob, SofaScore, Flashscore, Transfermarkt, sitio de la liga. Si de verdad no existe el dato después de buscar, escribe QUÉ buscaste y dónde. Esto vale para Colombia (tabla de cuadrangulares), copas (Copa Uruguay, AFC, CAF) y ligas chicas. ESPN ya trae además: Arabia Saudita, League One/Two, Ligue 2, Escocia Championship, A-League, Dinamarca, LaLiga 2, 2. Bundesliga, Grecia, Serie B, Japón J1, Eerste Divisie y Sudáfrica (`estadisticas_espn.json`).
13. **Champions / Europa / Conference / Libertadores (8-dic):** el escáner ya NO se salta las copas. Usa los partidos de la propia copa (`estadisticas_espn.json`, liga "Champions League" etc., bloque `todos` = todos sus partidos de esa copa sin separar casa/fuera, mínimo 4). Son muestras chicas (5–6 partidos): trátalo como experimental (stake 0.5, no escalón solo con eso) y contrasta con la liga local de cada equipo y con la web (bajas, rotación, qué se juega en la fase). Nunca "sin datos" en copas: además de ESPN, busca en UEFA.com/FotMob/SofaScore los promedios de la fase (remates, córners, tarjetas) y el árbitro.
14. **Córners: tendencia reciente y estilo (10-dic, el usuario lo detectó).** Antes de un pick o escalón de córners mira los ÚLTIMOS 5 partidos (todos, no solo casa/fuera) además del promedio de 10, y los partidos de eliminación directa aparte. Si los últimos 5 contradicen el promedio, manda lo reciente. Mira el estilo: remates altos con pocos córners = equipo que llega por dentro (ej. Cruz Azul: 20 remates y 1 córner en Toluca; 4 y 3 córners totales en las semis). Ida de una final o partido de eliminación = menos córners que la liga.
15. **API-Football suspendida (sin correo de aviso; revisado 11-dic).** Ya no se depende de ella: la lista de ligas para pedir Pinnacle sale de BetPlay (`oddspapi.liga_de_betplay`) y TODOS los partidos de Pinnacle (no solo copas) se publican como "solo cuotas" para que el detector los compare con BetPlay. Si una noche aparece "sin Pinnacle", revisa en el log la línea "oddspapi: ligas a consultar" y el cupo del día.
16. BetPlay se lee país por país (lista completa). Antes el filtro de femenino ("liga f") borraba LaLiga, Bundesliga, Liga Portugal y Süper Lig: picks de esas ligas faltaban hasta el 11-dic. Cada noche se guarda docs/data/faltan_betplay.json con partidos de nuestras ligas que están en ESPN y no en BetPlay; revísalo antes de decir que un partido "no está".
17. **ESCALÓN DIARIO CON ANÁLISIS DE JUEGO (11-dic, pedido del usuario; manda sobre 1, 9, 10 y 11 en lo que choque).** Siempre hay escalón: de 10+ partidos sale al menos uno. Método:
   - **Cobertura total (pedido del usuario: "un sábado hay 50 partidos en BetPlay").** Paso 1: TODOS los partidos de BetPlay del día pasan por el filtro de datos (escáner ESPN de córners/remates/tiros/tarjetas por equipo y contexto, todas las líneas de Kambi, Pinnacle, rachas). Anota en el reporte cuántos partidos se revisaron. Paso 2: los 10–15 mejores candidatos (de cualquier mercado) se estudian a fondo en la web, uno por uno. De ahí salen escalones (uno o varios), picks y soñadora. Estudio a fondo de cada candidato: últimos 5 de cada equipo EN ESE CONTEXTO (local/visita, contra rivales de arriba/abajo), últimos 5 enfrentamientos directos, estilo de juego (posesión, se encierra, llega por dentro o por bandas), qué se juega cada uno, bajas y alineación probable.
   - El escalón sale del partido, no de la cuota: primero cómo se va a jugar, después el mercado que encaja (cualquier mercado de BetPlay). La cuota de Pinnacle es un control, no la razón.
   - **Cuota objetivo 1.35–1.55** (como Cruz Azul menos de 10.5 córners a 1.50). 1.25–1.30 solo si no hay nada en el rango con análisis sólido, y nunca 3 seguidos tan bajos.
   - Preferir mercados de conteo con colchón (córners, remates, faltas) y favoritos claros con plantilla completa. Goles "más de 1.5/2.5" solo si ambos equipos vienen con partidos abiertos comprobados en ese contexto.
   - En el reporte: el escalón, la razón de juego en 2–3 líneas y **"lo que lo puede tumbar"** en una línea (ej. "Elche contra equipos de arriba suele quedar 1-0 o 0-0").
   - Picks y soñadora como siempre; errores de cuota aparte, en su aviso.
18. **Copas con rotación (16-dic, Palace–Sunderland más de 23.5 remates perdió: 17).** Si un equipo sale con suplentes o juveniles (copa nacional, partido antes de un clásico de liga), NO uses sus promedios de remates, córners ni goles del primer equipo para mercados de conteo "más de": los suplentes rematan y presionan menos y el partido se vuelve lento. En esos partidos el escalón va por resultado (empate no apuesta / doble oportunidad del que rota menos) o se busca en otro partido. Si BetPlay SUBE la línea tras salir las alineaciones, no la persigas con datos viejos.
# >>> FIN REGLAS VIGENTES <<<

# Notas del analista (leer antes de cada corrida)

## Pedidos pendientes del usuario
- (ninguno)

## Lecciones de método
- ESCALERA: busca en TODOS los mercados con cuota 1.25–1.60 (córners y tarjetas totales y por equipo, doble oportunidad, goles, hándicap), no solo 1X2 y goles. El 24-nov se dijo "no hay escalón" mirando solo 1X2/goles y el usuario lo cuestionó con razón. Prioriza partidos de la misma liga (sin sesgo de datos).
- ESCALERA, REGLA NUEVA (26-nov, pedido del usuario: "es diario, sin forzar"): NO exigir la cuota mínima de valor (1.04/p). En 1.25–1.60 BetPlay cobra 5–7 % de margen y esa regla casi nunca se cumple (mar 24 Hibernian fue el escalón 8; mié y jue quedaron sin escalón). La escalera usa la regla de "más probables": probabilidad ≥ 70 % (Pinnacle sin margen o modelo respaldado) y EV ≥ −3 %, es decir cuota mínima = 0.97/p. Dar SIEMPRE un escalón diario si alguno la cumple; decir "no hay" solo si ninguno de todos los mercados la cumple.
- Estadísticas domésticas en copas europeas: los equipos que dominan ligas débiles (Galatasaray, PSV, Feyenoord, Porto, AEK, Brujas, Olympiakos, Celtic) tienen "a favor" inflado y "en contra" bajo. Contra rivales de Champions eso NO se sostiene. Ejemplo: Galatasaray saca 7.2 córners en casa en Turquía, pero en la Champions pasada promedió 4 por partido y esta temporada remata ~8 por partido. Antes de usar datos domésticos en copas, búscale al equipo sus números en la competición (uefa.com/.../clubs/ID/statistics, Squawka, FotMob).
- Patrón: el modelo doméstico casi siempre da "más córners" para el equipo inferior y "menos tarjetas" en Champions; el mercado tiene razón en general (los árbitros UEFA sacan ~4 amarillas por partido, más que Serie A/Eredivisie esta temporada). Trátalo como sesgo, no como ventaja.
- Tiros, tiros a puerta y atajadas: las cifras de football-data (HS/HST) no coinciden con Opta (con lo que liquida BetPlay); el modelo sale sesgado a "menos". No apostar esos mercados sin datos Opta de la temporada.
- Donde el sesgo juega A FAVOR (equipo grande contra rival claramente más débil que su liga) o donde ambos equipos son de ligas top, los datos domésticos sí sirven.

- Antes de usar córners de liga en Europa League/Conference, mira los de la propia copa en uefa.com/uefaeuropaleague/clubs/ID/statistics: el 24-nov Celta (3.4 en casa en LaLiga) sacaba 7.75 por partido en la EL y Bournemouth 6.5; el "menos de 9.5" era un error.
- Si los datos de la copa y los de liga se contradicen (Dortmund 9 córners fuera en UCL vs Arsenal que concede 2.9 en casa; Slovan 1.5 en UCL vs Betis que concede 6.3 fuera), no se va contra el mercado.
- La página (index.html) solo muestra en la pestaña Partidos los partidos con la fecha MÁS ALTA de partidos[]. Pon ahí solo los del día D; los de días siguientes van en otros_partidos ("Mañana ..." / "Jue 26 ...").
- Pinnacle vía hoy.json solo cubre copas; para ligas domésticas no hay precio de referencia: usa el promedio modelo + BetPlay sin margen y el log de cuotas_ahora (los logs se leen con get_job_logs; la descarga directa de logs está bloqueada).

- El comparador del bot (errores.json) puede emparejar el partido equivocado: el 25-nov marcó Atlético–Viking "ambos marcan NO" a 2.18 (+16 %) con cuotas del partido SUB-19 (pocas decenas de mercados y "Total Goals by Atlético Madrid U19"). Si n_mercados es muy bajo para un partido grande, verifica con cuotas_ahora "ruta:..." antes de usarlo.
- Tras recalcular el escáner con promedio simple y promediar con BetPlay, casi todo queda entre -3 % y +4 %: las "ventajas" de 15-45 % del escáner son humo. Las únicas líneas que se acercan al mínimo suelen ser colas (cuotas 2.3+) con muestras de 4 partidos de copa: no publicarlas.
- No ir a "más córners" de un equipo que viene de una goleada grave en su último partido (Dundee 0-8 → 3 córners el 24-nov): el mercado lo descuenta mejor que los últimos 10.
- Para republicar la página: Artifact read sin path (guarda el HTML completo), leerlo entero y publicar ese archivo como file_path con files {"data.json": ...}.

- Cuotas largas (4.0+): quitar el margen de Pinnacle en partes iguales (proporcional) infla la probabilidad de los "longshots" y fabrica ventajas falsas (26-nov: menos de 1.5 goles a 7.00 en Lyon y Beşiktaş, Ajax pierde a 15, más de 4.5 goles en Olympiakos–Milan). Para cuotas largas usa el método potencia (p_i = (1/o_i)^k con k tal que sumen 1) antes de calcular EV; con eso casi todas desaparecen.
- Antes de "Milan/Juve menos córners": mira también si el equipo está obligado a ganar en la tabla de la fase de liga (Milan 28.º el 26-nov) y separa casa/fuera en la propia copa (la media de 4 partidos la infla un solo partido en casa).

## Candidatos vistos el 23-nov 11 p. m. (re-verificar cuotas, alineaciones y árbitro)
- Jue 26 Olympiakos–Milan: Milan menos de 3.5 córners (2.08) / menos de 4.5 (1.55). Milan saca solo 3.0 córners fuera en Serie A.
- Jue 26 Celta–Bournemouth: DESCARTADO el 24-nov (en la EL los dos sacan muchos córners).
- Jue 26 Juventus–Omonia: Juventus más de 6.5 córners (1.98). Juve saca 7.5 en casa en Serie A; Omonia es más débil (sesgo a favor). Ojo a rotaciones.
- Jue 26 NEC–Rennes: NEC más de 4.5 córners (1.88). NEC saca 7.6 en casa; Rennes concede 5.2 fuera.
- Jue 26 Crystal Palace–Real Sociedad: Real Sociedad más de 4.5 córners (1.93).
- Mar 24 / Mié 25: 1X2, goles y ambos marcan de Champions sin valor contra Pinnacle (BetPlay paga por debajo en todo). Rechazados por sesgo: Galatasaray más córners, Lens más córners, Napoli/Roma más córners, menos tarjetas en Inter–Stuttgart y Feyenoord–Porto, menos córners de Real Madrid.
- Árbitros de la jornada 5 de Champions sin publicar al 23-nov 11 p. m.

- Jue 26 Crystal Palace–Real Sociedad: Real Sociedad más de 4.5 córners (1.93) quedó en la soñadora del 24-nov. Revisar alineaciones y la cuota el jueves.

## Aprendizaje diario (desde 26-nov)
- Después de liquidar el día anterior (paso 2), corre `python -m src.calibracion RUTA/data.json` (el data.json ya actualizado) y lee `docs/calibracion.md` ANTES de analizar. Haz commit de calibracion.md.
- Aplica sus reglas: grupo con n ≥ 20 y acierto real 8+ puntos bajo lo prometido → recorta esas probabilidades o deja ese mercado; n < 20 → solo alerta, pero dilo en los avisos.
- Alerta al 26-nov: "córners menos" va 1 de 5 (prometía 69 %). Hasta que haya más casos, exige más margen en "menos córners" de un equipo, sobre todo si ese equipo necesita ganar o va de favorito.
- Cada error nuevo (dato malo, sesgo, regla mal aplicada) se anota aquí con fecha, en una línea, para no repetirlo.
- 26-nov: la corrida soltó Milan menos de 3.5 córners (1.95, mínimo 1.89) y Real Sociedad más de 4.5 córners, y los dos se dieron (Milan 1 córner, RS 7). Regla: si un pick del día anterior sigue en o por encima de su mínimo, no lo quites solo porque bajó la cuota; quítalo únicamente con un dato nuevo concreto (baja, alineación, árbitro) y dilo.

## ESCALONES 10 A 13 (meta ampliada a 2 millones, 26-nov): MODO CUIDADOSO
Pedido del usuario: "seamos más cuidadosos con los siguientes 4 escalones". Hoy (esc. 9) se ganó a un gol de perder. Para estos 4 escalones, por encima de la regla general de escalera:
1. Probabilidad ≥ 75 % y con DOS fuentes de acuerdo: Pinnacle sin margen ≥ 72 % Y modelo/datos propios ≥ 75 %. Por la calibración (el tramo 1.25–1.60 promete 74 % y acierta 55 %), réstale 5 puntos a tu probabilidad antes de comparar.
2. Colchón: la línea debe quedar lejos de lo esperado. Ej.: goles esperados 2.4 → no "menos de 3.5" (un gol tardío lo tumba); mejor "menos de 4.5" o mercado de un equipo. En córners/tarjetas, la línea a 2+ unidades del promedio esperado.
3. Evitar: partidos donde alguien necesita remontar o ganar sí o sí (sube el riesgo de goles/córners tardíos), cruces de ligas de distinto nivel (sesgo de copas), árbitro desconocido en tarjetas, datos de menos de 6 partidos.
4. Preferir partidos con alineación o árbitro ya confirmados y avisar al usuario que lo revise 1 hora antes.
5. Si nada cumple, NO hay escalón ese día: decirlo con los 2–3 candidatos más cercanos y por qué fallan. La escalera es diaria, pero en estos 4 escalones se permite saltar días.
6. Recordar al usuario la protección sugerida: al ganar el escalón 10, retirar los 20,000 iniciales y parte de la ganancia.

- 27-nov: escalón 10 saltado (modo cuidadoso): ninguna línea 1.25–1.60 tenía 75 % con dos fuentes y colchón. Lección: en ligas sin Pinnacle, revisa los marcadores reales de los últimos partidos de la misma fase (Bucaramanga 5 y 4 goles en cuadrangulares) antes de proponer "menos de 3.5" de escalera aunque BetPlay dé 74 %.
- 27-nov: antes de publicar un "más goles" por promedios de temporada, contrástalo con un modelo externo (Sports Mole/Opta) y con la cuota: el revisor tumbó Groningen–Willem II más de 3.5 (2.12) porque el 50 % propio era optimista.

- 28-nov: hoy.json ya trae Pinnacle para ligas domésticas (Premier, Championship, Serie A, Ligue 1, MLS, Liga MX, Brasil, Argentina). Usar Pinnacle (método potencia) como ancla en esas ligas; la nota de arriba sobre "Pinnacle solo copas" quedó vieja.
- 28-nov: antes de usar una media de córners de casa, mira si la infla un solo partido (Preston 5.6 con un 16 contra Lincoln → 4.1 sin él; Angers 6.0 con un 12). Usa mediana o quita el atípico.
- 28-nov: MLS ronda 1 (al mejor de 3): el local del partido 2 perdió el 1 y está obligado; los "menos de 4.5 goles" a 1.25–1.32 no sirven para la escalera cuidadosa.
- 28-nov: escalón 10 saltado otra vez (2.º día). Si mañana tampoco hay, dilo igual: la regla del modo cuidadoso permite saltar días.
- 29-nov: escalón 10 saltado (3.er día). Revisión a fondo del domingo hecha (34 partidos con mercados + cuadrangular y Liguilla). Picks: Standard gana 6.25 y Como gana 2.06.
- 29-nov: si el revisor deja un pick de tarjetas en 44–47 % con la mínima por encima de la cuota, NO se publica (Santa Fe–Nacional más de 5.5 perdió con 5).
- 29-nov: campeón ya coronado (Flamengo) con bajas y celebración cercana: restarle 3 puntos a Pinnacle antes de comparar; el +5.7 % desapareció.
- 29-nov: BetPlay (lista de Kambi) solo muestra unas 22 horas hacia adelante y esta vez no traía LaLiga ni Bundesliga aunque hoy.json sí: no asumir que BetPlay ofrece los partidos de hoy.json. otros_partidos solo puede llevar el día D si la lista no trae el siguiente.
- 29-nov: los logs de cuotas_ahora con mercados se guardan en archivos (get_job_logs con tail grande); parsear con script en vez de leerlos.

## ESCALERA "SOMBRA" (pedido del usuario 30-nov)
El usuario quiere saber cómo salieron los candidatos a escalón que descartamos. Desde hoy, cada noche al liquidar:
- Liquida también los 2–3 candidatos a escalón descartados del día anterior (los de "Los más cercanos" en el aviso de escalón) y guárdalos en docs/escalera_sombra.csv (fecha, partido, selección, cuota, prob, motivo del descarte, resultado, ganó sí/no).
- (Liquidados el 30-nov con lo que dijo el usuario; ver escalera_sombra.csv.) Antes pendientes: 27-nov Groningen–Willem II menos de 4.5 goles 1.27; Fluminense–Cruzeiro menos de 12.5 córners 1.28. 28-nov Derby–Watford menos de 3.5 goles 1.32; América o empate vs Monterrey 1.30; Charleroi menos de 7.5 córners 1.30. 29-nov Flamengo sin empate 1.29; Mirassol–Athletico menos de 3.5 goles 1.32; Atlético-MG–Vasco más de 1.5 goles 1.26. Ya conocido: 27-nov Cali–Bucaramanga menos de 3.5 goles 1.27 → 1-1, habría ganado.
- En el reporte, un aviso corto: "Escalera sombra: X de Y candidatos descartados habrían ganado". Con 20+ casos, si los descartados ganan ≥ 80 %, el modo cuidadoso es demasiado estricto y hay que decírselo al usuario.

## AJUSTE AL MODO CUIDADOSO (30-nov, tras la escalera sombra)
Escalera sombra 27–29 nov: 7 de 9 descartados habrían ganado. Los 2 que perdieron (América o empate; Flamengo sin empate) eran justo los descartados por MOTIVACIÓN (rival obligado a ganar / favorito ya campeón con bajas). Los descartados solo por "colchón", datos escasos o "menos córners" ganaron todos (6 de 6). Muestra chica (9), pero la dirección es clara:
1. El filtro de MOTIVACIÓN se mantiene y se refuerza: nada de escalón donde el favorito no se juega nada o el rival está obligado a ganar y el pick depende de que no lo logre.
2. El requisito de COLCHÓN se afloja: para "menos de X goles" basta con que la línea quede al menos 1.0 gol por encima de los goles esperados (antes 2.0). Para córners/tarjetas, al menos 2.0 por encima/debajo del promedio esperado (antes 2+, se deja igual).
3. Se mantiene: probabilidad ≥ 75 % con dos fuentes de acuerdo y el recorte de 5 puntos por la calibración del tramo 1.25–1.60.
4. Sigue la escalera sombra cada noche. Con 20+ casos se vuelve a revisar.

- 30-nov: la lista de cuotas_ahora ("@24" y "lista@48") NO trajo Turquía, LaLiga ni Liga Portugal aunque BetPlay sí los tenía: hay que pedirlos por liga ("ruta:turkey/super_lig|*", "ruta:spain/la_liga|*", "ruta:portugal/primeira_liga|*", "ruta:england/premier_league|*"). "portugal/liga_portugal" y "colombia/primera_a" fallan.
- 30-nov: antes de usar la media de córners "fuera" de los últimos 10, compárala con la de 75 partidos de hoy.json (mercados.datos): Atalanta 3.4 en 10 (con Milan, Juve, Roma, Fiorentina) vs 5.3 en 75. Si difieren mucho, manda la larga y el mercado.
- 30-nov: escalón 10 = Casa Pia–Braga menos de 3.5 goles a 1.32 (Pinnacle 74.5 %, modelo 77.5 %, revisor 74–76 %). En el límite del modo cuidadoso.
- Escalera sombra pendiente de liquidar (30-nov): Cagliari–Milan menos de 3.5 goles 1.35 (modelo propio bajo tras el recorte); Beşiktaş o empate vs Galatasaray 1.37 (Pinnacle 70.5 %, derbi).
- 1-dic (00:36): escalón 10 GANADO (Casa Pia–Braga 1-1, 541 × 1.32 = 714). El usuario decidió SEGUIR CON LOS 714 COMPLETOS, sin retirar nada. Escalón 11 = 714 (miles). No vuelvas a sugerir la protección de retiro salvo que él pregunte.
- Escalera sombra liquidada (1-dic): Cagliari–Milan menos de 3.5 ✅ (0-1) y Beşiktaş o empate ✅ (1-1). Acumulado 9 de 11.
- 1-dic: escalón 11 saltado. Pendientes de sombra para liquidar el 2-dic: gana Inter vs Genoa 1.29 (rotación de Chivu, 73–74 %), gana Bayern vs Hertha 1.27 (sin Kane, Musiala, Olise, Neuer, Davies, Gnabry), Bucaramanga–Cali menos de 3.5 goles 1.25 (Bucaramanga obligado).
- 1-dic: pick de valor Genoa menos de 2.5 tarjetas 1.48 (árbitro Crezzini ~2.3 amarillas). El revisor tumbó Peterborough más de 4.5 córners: el "córners en contra en casa" de football-data (Orient 6.9) no coincidió con APWin (4.9). Regla: antes de un "más córners" de un equipo, contrasta los córners concedidos del rival con una segunda fuente.
- 1-dic: hoy.json solo traía Pinnacle de la AFC (madrugada). Para copas nacionales (Pokal, Coppa, Copa del Rey) usar cuotas de otras casas en previas (bet365, Betfred) como ancla.
- 1-dic: un dato del escáner con córners altos y remates/goles casi nulos (Arbroath fuera: 5.0 córners, 4.9 remates, 0.3 goles) es sospechoso de atípico: no publicar sin ver partido a partido.

## BOT: APUESTAS DE PRUEBA POR ERROR DE PRECIO (desde 1-dic-2026, aprobado por el usuario)
- El libro del bot (docs/data/apuestas_bot.json) ahora anota apuestas de PRUEBA con origen "error_precio": BetPlay paga 5–25 % más que Pinnacle sin margen, cuota ≤ 4.0, una por partido, máx. 5 por día, stake 1 u. NO usa el modelo propio ni el veredicto (lo guarda en "veredicto_detector" para analizar después). Las de origen "modelo" siguen igual (hoy no salen porque el bot aprendió a pesar 100 % el mercado).
- En la página, estas apuestas van SIEMPRE marcadas como "Prueba del bot (no es pick)". Nunca las mezcles con los picks ni con la escalera.
- Es un grupo de control: en el reporte, una línea corta comparando "error de precio puro" (resumen.por_origen.error_precio) contra los picks del análisis. Con 50+ cerradas de cada lado, decirle al usuario qué rinde mejor.

- 2-dic: escalera sombra 11 de 14. Los 3 descartes que perdieron fueron por MOTIVACIÓN (0 de 3); los 11 descartados por colchón/probabilidad ganaron todos. A los 20 casos, proponer al usuario aflojar el umbral de probabilidad (no el de motivación).
- 2-dic: escalón 11 saltado (2.º día). Sombra pendiente para el 3-dic: Remo–Corinthians menos de 3.5 goles 1.33 (prob. tras recorte), Grêmio–Mirassol menos de 3.5 1.37 (motivación: Grêmio obligado), gana Celtic en Dundee 1.38 (74 %).
- 2-dic: un sub-agente de contexto confundió la forma de Kilmarnock con la de dic-2025 ("6 sin ganar, 0-0 en St Mirren"; real: ganó 4-1 el 28-nov). Los resultados de forma se toman de hoy.json (forma.ultimos) o ESPN, no de previas de Sports Mole sin fecha.
- 2-dic: St Johnstone ascendió en abril-2026: sus promedios "en casa" de football-data mezclan la Championship. No usar sus córners/tarjetas concedidos hasta tener 8+ partidos de Premiership.
- 2-dic: en la última fecha de una liga (Brasileirão), Pinnacle ya descuenta la motivación; las "ventajas" de 3–5 % del equipo sin nada en juego (Bahia) son humo.

## Remates, a puerta, faltas, atajadas, córners y tarjetas con ESPN (2-dic)
- Fuente: ESPN (datos Opta), sin clave. `docs/data/estadisticas_espn.json` = últimos 10 de liga en casa / fuera de cada equipo, con a favor y en contra. Se actualiza solo a las 12:20 a. m. (workflow espn.yml).
- Ligas: Premier, Championship, LaLiga, Serie A, Bundesliga, Ligue 1, Eredivisie, Portugal, Escocia, Bélgica, Turquía y en América: **Colombia, Brasil, Brasil B, Argentina, México, MLS, Chile, Ecuador, Perú, Uruguay, Paraguay, Bolivia** (+ Libertadores/Sudamericana guardadas, sin usarlas en promedios).
- El escáner de BetPlay (`mercados_stats.json`) ya usa ESPN para las ligas de América que antes no tenían estos datos.
- Método calibrado (ver `docs/calibracion_tiros.md`, 1.147 partidos sin mirar el futuro): esperado = w·(promedio del equipo y del rival) + (1−w)·media de la liga; luego binomial negativa con su factor. Pesos y factores en `docs/data/factores_tiros.json`. Los totales del partido se acercan mucho a la media de la liga (w 0.2–0.5): no te dejes llevar por un equipo que "siempre" tira mucho.
- Calibración: dentro de ±5 puntos en casi todos los tramos. Las probabilidades reales casi nunca pasan de 65–70 % en la línea principal: el valor sale de líneas mal puestas en BetPlay, no de "seguros". Úsalo para picks de valor; para la escalera solo líneas alejadas (2+ unidades de colchón).
- En el análisis por partido muestra siempre: remates, a puerta, córners, faltas y tarjetas esperados de cada equipo (casa/fuera) + la línea de BetPlay + justo/caro.

## Apuestas propias del usuario (2-dic)
- En la base `apuestas` las de tipo "propia" son del usuario; el campo `motivo` dice "análisis" o "diversión". Medir solo las de análisis. Liquidarlas con resultado real, pero NO sumarlas al récord del bot ni a la calibración. Sirven para comparar: cuando el usuario acierte algo que el bot descartó, anotar qué vio él.
- Escalón 11 jugado 2-dic: Dundee FC vs Celtic, gana Celtic @1.44, monto 750. GANADO (1-3). Escalón 12 = 1,080 (miles).

## 3-dic
- Escalón 12 saltado (1.er día). Sombra pendiente para el 4-dic: Monterrey–Chivas menos de 3.5 goles 1.30 (Pinnacle 73.9 %), Tottenham menos de 2.5 goles propios 1.25 (75.7 % vía Pinnacle), gana Juventus vs Sassuolo 1.34 (71 %, rotación). Escalera sombra acumulada: 14 de 17.
- 3-dic: hoy.json solo trajo 8 partidos y errores.json vino vacío; el análisis salió de cuotas_ahora ("@22" + rutas de Copa del Rey, Coppa, Premier). Para el escáner de props usé un script propio con espn_partidos.json + factores_tiros.json (esperado = w·base + (1−w)·media de liga, binomial negativa) y promedié con BetPlay sin margen: casi todo quedó entre −5 % y +5 %.
- 3-dic: si el revisor deja la prob. en un punto donde la mínima (1.04/p) supera la cuota, no se publica aunque el modelo diga +5 % (Monterrey más de 4.5 córners: 57 % → mínima 1.82 vs 1.80).
- 3-dic: en Coppa Italia con rotación fuerte, no usar remates de liga del rival de agosto–septiembre: mirar las últimas salidas contra equipos fuertes (Sassuolo 7 y 6 remates en Como y Roma vs media 14).
- Leverkusen–Leipzig (pedido del 2-dic) era de la Pokal del 2-dic: ya se había jugado. Marcado hecho.

## RETO 2 — ESCALERA DESDE 250 MIL (3-dic) — REEMPLAZA AL MODO CUIDADOSO
- El reto 1 se perdió en el escalón 12 (Tottenham–Fulham, 3-dic; 11 escalones ganados, 20 mil → 1.080.000). Reto 2 (`retos/r1796334720000`) perdido el 4-dic. Reto 3 y 4 perdidos (ver regla 6 arriba para el reto activo).
- **Hay escalón TODOS los días.** Nunca dejes la escalera vacía. Si nada cumple, pon la opción más probable que haya y dilo ("escalón de menor confianza").
- **Vuelven las reglas de antes (las de los escalones 1–9):** prob ≥ 70 % (sin recorte de 5 puntos), EV ≥ −3 %, cuota final 1.25–1.60. Colchón: el de antes. Se quita el modo cuidadoso de los escalones 10–13.
- **Se permiten combinadas de 2 selecciones** (pedido del usuario), por ejemplo un favorito a 1.18 + otro a 1.20 para llegar a ~1.40:
  - De partidos DISTINTOS. Cada selección con prob ≥ 80 % y que no dependa de rotaciones.
  - Probabilidad combinada (multiplicada) ≥ 70 %. Cuota combinada 1.30–1.55.
  - Prefiere una sola selección cuando haya una de igual probabilidad: la combinada paga dos márgenes de la casa.
  - Muestra siempre la probabilidad de cada pata y la total.
- En el reporte: el escalón va primero, con la opción B (alternativa) y la hora límite.

## Goles por equipo y empate no apuesta (3-dic)
- El detector ahora compara contra Pinnacle también: **goles de cada equipo** ("equipo marca" = más de 0.5, y líneas 1.5/2.5/3.5) y **empate no apuesta**. Los goles por equipo salen de los goles esperados que reproducen el 1X2 y el total de Pinnacle (Poisson).
- En el análisis de cada partido muestra siempre: probabilidad de que marque cada equipo, su cuota justa y lo que paga BetPlay. Ejemplo 3-dic: "Fulham marca" a 1.50 pedía 67 %; justo era 61 % (1.63). Ganó, pero estaba caro.
- Para la escalera, los mercados de equipo (por ejemplo "favorito marca" o "rival menos de 1.5 goles") cuentan igual que cualquier otro si cumplen prob ≥ 70 % y cuota 1.25–1.60.

## Varios escalones en un día (3-dic, pedido del usuario)
- Si en el día hay más de una opción que cumple la regla de escalera, propón hasta 3 escalones **en orden de hora**: escalón A, B, C.
- Cada escalón siguiente debe empezar **después de que termine el anterior** (deja ~2 h entre inicios), porque se juega con lo que pagó el anterior. Si se solapan, no sirve: escoge el mejor de los dos.
- Cada uno cumple solo la regla completa (prob ≥ 70 %, cuota 1.25–1.60, partido distinto). No bajes la exigencia para llenar el segundo o el tercero.
- En el reporte: "Escalón A (hora) → si gana, Escalón B (hora) con el monto nuevo". En `escalera` del reporte va el A; los demás en `escalera_extra` [{partido, hora, seleccion, cuota_ref, cuota_minima, prob, razon}].

## Alineaciones y remates (3-dic)
- El modelo de remates/córners no lee alineaciones. Cuando haya once confirmado (o el usuario mande pantallazo), ajusta a mano: sin delantero centro o sin el creador principal, baja los remates del equipo un 10–15 % y sus córners un 5–10 %. Dilo en la razón. Ej.: Tottenham–Fulham 3-dic, Tottenham sin 9 (sin Solanke).

## 4-dic
- Reto 2: escalón 1 GANADO (Monterrey 0-0 Chivas, 250 × 1.27 = 317.5). Escalón 2 propuesto: Alavés–Espanyol menos de 3.5 a 1.28 (menor confianza, 74–77 %); opción B Molde–Viking ambos marcan 1.25. Sombra pendiente para el 5-dic: Telstar–Groningen no empate 1.27 (empates 2/7 y 2/6), Molde–Viking ambos marcan 1.25 (si no se usó).
- Escalera sombra: 17 de 20 (85 %). Los 3 perdidos fueron descartes por motivación. Conclusión a los 20 casos: el umbral de probabilidad del modo cuidadoso era demasiado estricto (ya reemplazado por el reto 2); el filtro de motivación se mantiene.
- 4-dic: hoy.json no trajo Pinnacle de ligas (solo la CAF). Sin Pinnacle, usar bet365 de las previas (Sports Mole / footballpredictions / kickoff.co.uk) como segunda fuente de mercado.
- 4-dic: el modelo de remates/tiros a puerta (w·equipo + (1−w)·liga) ENCOGE DEMASIADO a los equipos extremos: dio "PSG menos de 5.5 tiros a puerta" a +19 % cuando PSG fuera tiró 5+ a puerta en 6 de 8. Antes de publicar un "menos" de un equipo top, mira su lista partido a partido.
- 4-dic: medias de 6–7 partidos se inflan con un atípico (Telstar 30 remates contra ADO): contar cuántos partidos pasan la línea (X de N) en vez de usar la media.
- 4-dic: para "no empate" (12) no te fíes del Poisson (subestima empates); mira la tasa real de empates de local en casa y visitante fuera.

## 5-dic (corrida adelantada del 4-dic, 11:40 p. m.)
- Liquidado 4-dic: Alavés menos de 6.5 tarjetas ❌ (6 amarillas + 1 roja), Roma DNB ❌ (Bologna 1-0), escalón 2 del reto 2 ❌ (2-2), soñadora vie ❌ (Al Nassr 1-0). Sombra: Molde–Viking ambos marcan ✅, Telstar–Groningen sin empate ❌. Escalera sombra 18 de 22. Picks sombra del 4-dic en picks_sombra.csv (Bologna 13 remates ✅, PSG 5 a puerta ✅ en menos de 5.5).
- Reporte del 5-dic publicado con "adelantado": true. Reto 3 (corregido a pedido del usuario: escalón A lo más temprano posible): A Watford–Millwall menos de 3.5 @1.35 (7:30 a. m., 20 mil), B Charlton–Birmingham menos de 3.5 @1.29 (10:00, 27 mil), C Santa Clara–Porto menos de 3.5 @1.27 (1:00 p. m., 34.8 mil); alternativa Braga–Arouca menos de 3.5 @1.32 (3:30 p. m.). Universitario–Huancayo y Guaraní–Trinidense del 4-dic: liquidar en la corrida de las 12:55 a. m. si hace falta (no tenían picks propios). Pendiente liquidar también: confianza Wolves–Southampton u3.5, Rayo–Levante u3.5, Villarreal 1X; valor Forest–Brighton menos de 4.5 tarjetas, Charlton más de 4.5 córners; soñadora B (incluye Lazio–Atalanta y Schalke–Dortmund del domingo 6).
- 5-dic: Pinnacle no trajo nada para el sábado (hoy.json sin c1/cx/c2 ni pinnacle); errores.json vacío. Las rutas "todo:ruta:pais/liga|*" sí traen el domingo: usarlas para la soñadora de varios días.
- 5-dic: la calibración marca el tramo 1.25–1.60 en 50 % real contra 74 % prometido (n = 14). Si llega a n ≥ 20 con esa brecha, recortar 8–10 puntos en ese tramo salvo goles "menos" con dos fuentes.
- 5-dic: el árbitro cambia las tarjetas por equipo más que la racha: Derby fuera 7 de 9 con ≤2 amarillas, pero con Tim Robinson (5.3 por partido) quedó en 48 %. Buscar el árbitro ANTES de proponer tarjetas.
- 5-dic: script de props reutilizable: emparejar grupo de Kambi con la liga de estadisticas_espn.json (no por nombre suelto: el difflib emparejó "Linfield" con "Banfield").
- 5-dic: el sábado arranca temprano: buscar el escalón A entre los partidos de las 7:30 a. m. (Championship) antes que en los de las 10:00.
- 5-dic 1 a. m. (re-chequeo): llegó Pinnacle del sábado y en los "menos de 3.5" de la Championship estaba 5–10 puntos por debajo de BetPlay sin margen (Charlton–Birmingham 67 % vs 75 %; Watford 69 % vs 77 %). Regla: un escalón o pick armado sin Pinnacle se re-chequea apenas llegue Pinnacle, con tope de +5 puntos. Escalera nueva: A Watford (1.33, 74 %) → B Santa Clara (1:00 p. m., 26.6 mil) → C Braga (3:30 p. m., 33.8 mil). Charlton u3.5 @1.30 a la escalera sombra.
- 5-dic: errores de precio con Pinnacle: Cruz Azul–Toluca (vuelta de semifinal, 10 p. m.) X2 @2.60 vs 41.7 % (+8.4 %, detector "respaldado"). No publicado como pick: no confirmé el marcador de la ida. Liquidarlo como sombra.

## 6-dic (corrida de la 1 a. m.)
- Liquidado 5-dic: confianza 2/3 (Wolves–Southampton u3.5 ❌ 4-1), valor 2/2 (Forest tarjetas ✅, Charlton córners ✅). Reto 3: escalón A Watford ✅ y el usuario jugó Estrasburgo–Lorient u3.5 ✅ (no Santa Clara). Escalones B/C propuestos (Santa Clara 2-2, Braga 3-2) habrían perdido. Escalón 3 = 34.126 mil.
- Regla nueva: en la escalera, si la prob. propia está +5 sobre Pinnacle, la cuota mínima se calcula con la de Pinnacle (los dos que perdieron el 5-dic estaban así).
- Regla nueva: no sumar puntos sobre Pinnacle en "menos goles" cuando juegan dos equipos de arriba que se juegan el ascenso/título (Wolves–Southampton).
- El detector emparejó Gençlerbirliği–Eyüpspor con el Sub-19 ("Sub19 Ligi", sin guion): +29 % falso y apuesta de prueba del bot anulada. Arreglado: EXCLUIR_KAMBI ahora incluye sub19/sub-19/sub-20/sub-18/sub-17.
- Calibración: tramo 1.25–1.60 en n = 17, 53 % real contra 73 % prometido. A los 20 casos, si sigue así, recortar 8–10 puntos en ese tramo (salvo "menos goles" con Pinnacle).
- Escalera sombra 22 de 27. Bucaramanga–Millonarios (descarte por motivación) ganó: motivación va 1 de 4.
- Sombra pendiente para el 7-dic: alternativa A Osasuna–Elche u3.5 1.27 (si no se usó); Chivas–Monterrey u3.5 1.33 (motivación); Medellín–Nacional u3.5 1.30 (motivación).
- Kambi nombra "Marsella - Niza" (no Marseille–Nice): el emparejador por nombre falla; buscar por hora + liga.
- El escáner ESPN de tarjetas da "menos tarjetas" con +15–35 % en derbis y partidos calientes (River, Newcastle–Sunderland, Schalke–Dortmund): es sesgo, no publicar sin árbitro y sin datos partido a partido.

## 7-dic (corrida de la 1 a. m.)
- Liquidado 6-dic: confianza 3/3 (Osasuna u3.5, Getafe u1.5, Sunderland u1.5), valor 1/2 (Genoa–Torino remates ✅, Osasuna–Elche u8.5 córners ❌ 12: Elche 11 yendo abajo). Escalera bot: Beşiktaş ✅, Juve u3.5 ❌ 4-0, Vancouver u4.5 ❌ 4-2. Sombra 25/30.
- Resultados del día anterior con córners/tarjetas/remates: workflow resultados_hoy.yml (inputs fecha=AAAAMMDD, ligas=esp.1,eng.1,...) — ESPN trae los 90'. Rápido y completo para ligas grandes y América.
- "lista@48" no trajo Turquía, LaLiga, Portugal ni la Champions de Asia: pedirlas con "todo:ruta:turkey/super_lig|*", "todo:ruta:spain/la_liga|*", "todo:ruta:portugal/primeira_liga|*", "ruta:afc_champions_league/all|*". "ruta:colombia/all|*" funciona (trae los cuadrangulares).
- Script de props reutilizable en esta corrida: parsear el log de Kambi (columna de mercado de 56 caracteres), esperado = w·promedio simple + (1−w)·media de liga con factores_tiros.json, binomial negativa, promedio con BetPlay sin margen. Goles por equipo desde Pinnacle: ajustar λ local/visita con Nelder-Mead a p1, p2 y más de 2.5 (vectorizado con numpy; la grilla en Python puro se demora > 2 min).
- Pendiente de liquidar el 8-dic: confianza Göztepe marca, Hibs u1.5, Moreirense u1.5; valor Cagliari +3.5 a puerta, Moreirense u3.5 córners; escalera A Göztepe → B Hibs. Sombra: Hibernian +3.5 córners @1.73 (fuentes no cuadran), Al Ain u1.5 @1.34.
- Soñadora martes–jueves: sale en la corrida del 8-dic (Champions).

## 8-dic (corrida de la 1 a. m.)
- Liquidado 7-dic: confianza 2/3 (Göztepe marca ✅, Hibs u1.5 ✅, Moreirense u1.5 ❌ 4-2), valor 0/2 (Cagliari +3.5 a puerta ❌ 3 con roja; Moreirense u3.5 córners ❌ 4). Escalera propuesta A+B habría ganado (sin reto activo). Sombra: Hibs +3.5 córners ✅ (6), Al Ain u1.5 ✅. Escalera sombra 25/32.
- CALIBRACIÓN: tramo 1.25–1.60 llegó a n = 23 con 61 % real vs 74 % prometido (−13). REGLA DESDE HOY: en ese tramo NUNCA sumar puntos sobre Pinnacle (usar Pinnacle puro o menos); sin Pinnacle, restar 8 puntos a la prob. propia antes de comparar. Revisar otra vez con n ≥ 40.
- 'Córners menos' de un equipo: 2 de 8 (prometía 65 %). SUSPENDIDO hasta nuevo aviso (no publicar).
- Soñadora mar–jue NO salió: el revisor tumbó 7 de 10 patas con bajas concretas (Napoli ~10 bajas, Feyenoord 5 defensas, Liverpool sin Gakpo/Ekitike/Gravenberch, Roma Malen/Koné, PSG sin Doué/Kvaratskhelia). Quedaron Man United gana @2.05, Shakhtar gana @1.70 (mié), Bayern–Slavia +3.5 @1.60. Mañana (9-dic): armar "soñadora B" con miércoles + jueves (Europa/Conference: pedir "todo:ruta:europa_league/all|*" y "todo:ruta:conference_league/all|*").
- Pendiente de liquidar el 9-dic: confianza Napoli 1X @1.26, Man United 1X @1.33, Villa–PSG u4.5 @1.28; escalón A Napoli 1X. Sombra: Viking u2.5 goles de Viking @1.38, Millwall +1.5 tarjetas @1.96 (árbitro Webb), Cardiff +4.5 córners @2.33.
- hoy.json trajo Pinnacle solo de Champions (mar y mié) y la AFC; nada de Championship. Script de esta corrida: ajustar λ con Nelder-Mead a 1X2 + totales de Pinnacle y evaluar todos los mercados de goles/DC/DNB/BTTS del log "todo:ruta:champions_league/all|*". OJO: emparejar "Total Goals by X" con el local por el nombre de Kambi ("Nápoles" vs "Napoli", "Bayern Múnich" vs "Bayern Munich") falló: usar el orden del evento, no el nombre.
- Previas web traen basura de otras temporadas (planetsport mostró un 0-1 "final" de un partido que no se jugó; kickoff mezcla rivales de años distintos). Solo usar datos con fecha visible.

## 9-dic (corrida de la 1 a. m.)
- Liquidado 8-dic: confianza 3/3 (Napoli 1X, Man United 1X, Villa–PSG u4.5). El usuario jugó Barcelona–City más de 2.5 @1.30 ✅: reto 5 en 42.9 mil (escalón 4). Sombra: Viking u2.5 ❌ (bien descartado), Millwall +1.5 tarjetas ✅ y Cardiff +4.5 córners ✅ (descartes de props que habrían ganado). Escalera sombra 26/33.
- Picks 9-dic: confianza Slovan u1.5 @1.32, Lille marca @1.29, Dortmund u2.5 @1.25. Escalón A Betis u2.5 @1.25 (12:45) → B Dortmund u2.5 (menor confianza). Soñadora B de 6 (Atlético, Leverkusen, Milan, RS–Torreense BTTS no, Rennes, Hearts) @29.3. Valor: ninguno.
- Pendiente liquidar el 10-dic: lo anterior + sombra (Bodø u2.5, Porto u1.5, Burnley +4.5 córners, Lincoln–Stoke u4.5 tarjetas; jueves: Lyon u1.5, Ararat–NEC u3.5, Marsella–Celta o2.5).
- La ruta "todo:ruta:england/championship|*" FALLA (HTTP error). Para la Championship usar nombres: "todo:Preston,Lincoln City,Derby,Southampton".
- Al revisor hay que darle las reglas de corte del día (confianza EV ≥ −5 %, escalera EV ≥ −3 %): si no, tumba los de confianza aplicando 1.04/p. Que solo juzgue datos, no el umbral.
- Colombia grupo A: Medellín 2-0 Nacional (6-dic); Santa Fe–Medellín (9-dic 7:30 p. m.) define la final. Nacional casi eliminado.
- Script de esta corrida (reutilizable): parse.py (log Kambi, columna de mercado de 55 caracteres + espacio; OJO "Menos" también empieza por "M": comparar con "Más"), modelo.py (λ por Nelder-Mead a 1X2 + o2.5 de Pinnacle → goles por equipo, DC, DNB, BTTS) y props.py (ESPN copa+liga, factores_tiros.json, binomial negativa, promedio con BetPlay sin margen).

## 10-dic (corrida de la 1 a. m.)
- Liquidado 9-dic: confianza 3/3 (Dortmund u2.5 ✅ 2-1). Sombra: Bodø u2.5 ✅, Lincoln–Stoke u4.5 tarjetas ✅ (4), Porto u1.5 ❌, Burnley +4.5 córners ❌. Escalera sombra 28/35; picks sombra 13/22.
- Picks 10-dic: confianza Juventus gana @1.30 (76.6 %), Celje u1.5 @1.27, AGF marca @1.29. Escalera nueva (sin reto activo): A Juve → B Bournemouth gana @1.26. Combinada corta 4 patas @2.75 (Juve, Celje u1.5, Midtjylland, Bournemouth). Valor: ninguno.
- Pendiente liquidar el 11-dic: todo lo anterior + sombra (OM–Celta o1.5; Midtjylland gana; AGF marca si no se usó; del 9-dic: Lyon u1.5, Ararat–NEC u3.5, Marsella–Celta o2.5).
- La ruta "todo:ruta:conference_league/all|*" y "europa_conference_league/all" dan HTTP 410: para la Conference usar nombres ("todo:Kairat Almaty,Brann,Riga FC,...", 9 por llamada).
- hoy.json trajo Pinnacle de TODA la EL/UECL + Cruz Azul–Chivas, y BetPlay embebido (betplay.mercados con en/tipo/op/linea/cuota) para 32 de 37: usar eso antes que parsear logs.
- Revisor: OM a puerta cerrada y con 4 de 5 partidos de EL con 1 gol → "más de 1.5" de Pinnacle 76.5 % no se sostiene. Regla: en "más goles" mirar la lista partido a partido del equipo en ESA competición (no solo Pinnacle) cuando hay sanción/puerta cerrada o equipo en crisis ofensiva.
- AGF juega de local europeo en Randers (Cepheus Park), no en Aarhus.
- Scripts de esta corrida (en el scratchpad, no en el repo): parse.py, modelo.py (Nelder-Mead a 1X2 + totales .5 + btts de Pinnacle), props.py, build.py/armar.py/final.py.

## 11-dic (corrida de la 1 a. m.)
- Liquidado 10-dic: confianza 3/3 (Juve 5-1, Celje u1.5, AGF marca). Combinada corta ❌ por Bournemouth 2-3 (rotado). Reto 6: escalón 3 Cruz Azul–Chivas u10.5 córners ✅ (8+2) → 50.7 mil. Bot: error_precio 0 de 8 (AGF–Twente 2 ❌, Atalanta u1.5 ❌, Esteghlal–Neftchi 1-1 ❌, Colombe–Simba 0-0 nula). Escalera sombra 30/37; picks sombra 14/26.
- PROBLEMA DEL BOT: API-Football responde "Your account is suspended"; fixtures.csv de football-data venía viejo (08–09/12) y OddsPapi no emparejó nada → hoy.json con 0 partidos y errores.json vacío. Sin Pinnacle. Hay que revisar la cuenta de API-Football (lo decide el usuario).
- Sin hoy.json, el análisis salió de cuotas_ahora ("@20" + "todo:ruta:..." por liga + nombres) con scripts en el scratchpad: parse.py (log Kambi), emp.py (rachas ESPN casa/fuera para goles/1X2/DNB/BTTS/goles por equipo vs BetPlay sin margen, tope +5), props.py (córners/tarjetas/remates con factores_tiros.json), build.py (partidos[] desde el log).
- Calibración tramo 1.25–1.60: n = 32, 72 % real vs 74 % prometido (−2): se cerró la brecha. Mantener Pinnacle puro donde lo haya; sin Pinnacle, tope +5 sobre BetPlay sin margen y revisor.
- Picks 11-dic: confianza Elche–Sevilla o1.5 @1.28, Heracles gana @1.26, Al-Kholood–Al Hilal o2.5 @1.38. Escalera A Al-Kholood o2.5 (9:50) → B Elche–Sevilla o1.5 (3 p. m., ~70 mil). Soñadora vie–dom 6 patas @16.1 (~5.4 %): Almería gana, Lecce–Sassuolo o2.5, Málaga–Barça BTTS, Niza–Lens BTTS, Como–Bolonia u3.5, Werder–Leverkusen o2.5. Valor: ninguno.
- Pendiente liquidar el 12-dic: lo anterior + sombra (Almería DNB @1.32, Auxerre +10.5 remates @1.75, Sevilla u15.5 remates @1.55; escalera sombra: Heracles si no se usa como escalón, Almería DNB). La soñadora se liquida el lunes 14.
- Lección (Bournemouth): favorito de copa casi clasificado con partido grande de liga en ≤ 3 días → no va de escalón ni pata de combinada sin once confirmado.
- Mapeo ESPN: "Nancy" se emparejaba con "Nantes" por difflib (Nancy no está en ESPN Ligue 2). Usar alias explícitos.

## 12-dic (corrida de la 1 a. m.)
- Liquidado 11-dic: confianza 2/3 (Heracles 4-0 ✅, Al-Kholood–Al Hilal 2-2 ✅, Elche–Sevilla 0-0 ❌). Reto 6 perdido con Elche (escalón 4). Soñadora vie–dom ❌ (Almería 3-3). Sombra: Almería DNB nula, Auxerre +10.5 remates ❌, Sevilla u15.5 remates ✅.
- hoy.json volvió a traer Pinnacle (96 partidos, OddsPapi). Con Pinnacle, los mercados de goles/1X2 de BetPlay quedan todos entre −1 % y −5 %: ningún pick de valor. Las "ventajas" salen solo en córners/tarjetas por equipo, donde el modelo simple y BetPlay discrepan hasta 20 puntos (Boro córners): no ir contra el mercado ahí.
- Picks 12-dic: confianza Cagliari–Venezia u3.5 @1.29, Kilmarnock 1X @1.28, Racing marca en Betis @1.32. Escalera reto 7: A Paderborn–Elversberg u4.5 tarjetas @1.37 (Badstübner 3.5 amarillas/partido en Bundesliga; FotMob decía 2.4 y era falso) → B Racing marca; alternativa B Angers–Strasbourg u4.5 tarjetas @1.46 (Pignard 3.43 en L1, 4.38 en todas). Combinada corta 4 patas @2.99 (31 %).
- Pendiente liquidar el 13-dic: todo lo anterior + sombra (Angers u4.5 tarjetas, Paderborn +4.5 córners, Boro u8.5 córners).
- Lección de fuentes: FotMob mezcla temporadas en la tarjeta del árbitro; usar valuestats/footballexpress para promedios de la temporada. madeinfoot (Ouest-France) bloquea la lectura automática; worldfootball.net también (robots).
- Script de esta corrida (scratchpad): scan.py ajusta λ Poisson a 1X2 + totales de Pinnacle y recorre los mercados embebidos de BetPlay en hoy.json (1X2, DC, DNB, goles, goles por equipo, BTTS, córners y tarjetas con binomial negativa promediada con BetPlay sin margen). hoy.json trae partidos duplicados con nombres distintos (QPR vs Watford / Queens Park Rangers vs Watford FC): deduplicar por betplay.id y por nombre.

## 13-dic (corrida de la 1 a. m.)
- Liquidado 12-dic: confianza 3/3 (Cagliari–Venezia 0-0, Kilmarnock 3-1, Racing marcó 1-1). Combinada corta de 4 ✅ @2.99. Escalón A Paderborn u4.5 tarjetas ✅ (4) y B Racing marca ✅, pero sin reto activo en la base. Alternativa B Angers u4.5 tarjetas ❌ (7). Sombra: Paderborn +4.5 córners ❌ (2), Boro u8.5 córners ✅ (4). Escalera sombra 30/38. Bot: primera 'error de precio' ganada (Zulte Waregem–Standard o3.5 @3.20, 4-2).
- Calibración tramo 1.25–1.60: n = 38, 74 % real vs 74 % prometido. Bien calibrado.
- Picks 13-dic: confianza Gençlerbirliği u1.5 propios @1.27 (5:30), Sunderland u1.5 propios @1.27 (9:00), Ajax–Cambuur o2.5 @1.27 (2 p. m.). Valor: Santa Fe–Bucaramanga empate @3.45 (ida de la final, 31 %). Escalera reto 7: A Sunderland u1.5 → B Hoffenheim +2.5 córners @1.30 (11:30); alternativa B Ajax o2.5. Combinada corta 4 @2.85 (Sunderland, Everton +2.5 córners, Hoffenheim +2.5 córners, Ajax o2.5).
- Pendiente liquidar el 14-dic: todo lo anterior + sombra (Atlético gana @1.38, Santa Fe–Buca u6.5 tarjetas @1.91, Willem II +3.5 córners @1.43, Gent–STVV gana STVV @3.30; escalera sombra Coventry–Villa X2 @1.25 y Ajax o2.5 si no se usa).
- ERROR DE LECTURA (13-dic): en espn_partidos.json `goles` es [local, visita] del partido, NO [propio, rival]. Al revisar las salidas de un equipo visitante, el segundo número es el suyo. Leí "Getafe 0-3 Valencia" como derrota de Valencia; el revisor lo cazó. El script eq.py del scratchpad imprime la fila cruda: invierte en las filas 'F'.
- Lección (Angers): en tarjetas usar el promedio MÁS ALTO del árbitro (liga vs todas las competiciones) y no ir a 'menos tarjetas' si se espera un 1-0 con un equipo encerrado.
- Final de Colombia 2026-II: ida dom 13 en El Campín (Santa Fe local), vuelta mié 16 en el Américo Montanini; global igual = penales. Liga MX: Chivas–Cruz Azul vuelta dom 13 9:07 p. m. (ida 2-1 Cruz Azul; Chivas necesita +2 en 90').
- Scripts de esta corrida (scratchpad, se pierden): scan.py (λ Poisson ajustada a Pinnacle 1X2+totales+btts; recorre mercados embebidos de BetPlay en hoy.json; córners/tarjetas con binomial negativa promediada con BetPlay sin margen), eq.py (partido a partido de un equipo desde espn_partidos.json), build.py (partidos[] y otros_partidos[] desde hoy.json y lista@48; deduplica por betplay y fusiona el par con/sin Pinnacle).

## 14-dic (corrida de la 1 a. m.)
- Liquidado 13-dic: confianza 2/3 (Gençlerbirliği u1.5 ✅, Ajax o2.5 ✅, Sunderland u1.5 ❌ 2-2). Valor: empate Santa Fe–Buca ❌ (0-2). Combinada de 4 ❌ (solo Sunderland). Escalón A Sunderland ❌ (reto 7 no registrado en la base); B Hoffenheim +2.5 córners y alternativa Ajax habrían ganado. Picks sombra 13-dic: 0 de 4 (bien descartados). Escalera sombra 32/40.
- Libro del bot: liquidadas a mano 5 pendientes (diario no las cerró): error_precio 1 de 11 (−7.8 u), modelo 7 de 18 (−2.1 u).
- Lunes: 57 partidos en BetPlay, solo 6 con Pinnacle (Serie A x2, Premier, LaLiga, Portugal, Turquía). errores.json vacío y ninguna línea de goles/1X2 por encima de Pinnacle.
- Picks 14-dic: confianza Espanyol–Celta u3.5 @1.26 (77 %), Juventus gana @1.40 (69 %). Valor experimental: Juventus menos de 19.5 remates @1.57 (68 %; modelo 87 % vs BetPlay 57 %). Escalón A reto 8 = Espanyol–Celta u3.5 (alternativa Juve–Monza u31.5 remates @1.32). Combinada corta 2 patas @1.76.
- Pendiente liquidar el 15-dic: todo lo anterior + sombra (Hull–Spurs o1.5 @1.28; Benfica gana @1.40; Atalanta–Genoa u4.5 tarjetas @1.36; Gaziantep +4.5 córners @2.33; escalera sombra Juve gana @1.40 y Juve–Monza u31.5 remates @1.32).
- Árbitros con promedio alto esta semana: Soto Grado 5.2 (LaLiga), David Silva 6.86 (Portugal). BetPlay no ofrecía tarjetas en Benfica–Braga.
- Publicar la página: Artifact read (sin path) guarda el HTML; hay que leer las 643 líneas y publicarlo como file_path con files {"data.json": ...}. Solo files sin file_path es rechazado.
- Martes 15: sale la soñadora mar–jue (Champions/EL/Conference + Copa del Rey, Coppa, EFL).

## 15-dic (corrida de la 1 a. m.)
- Liquidado 14-dic: confianza 1/2 (Espanyol u3.5 ✅ 1-1, Juventus gana ❌ 1-2), valor Juve u19.5 remates ✅ (13), combinada ❌. Escalón A Espanyol ✅ y alternativa Juve–Monza u31.5 remates ✅ (18). Sombra: Hull o1.5 ✅, Benfica ✅, Atalanta u4.5 tarjetas ✅ (2), Gaziantep +4.5 córners ❌ (1).
- Sin Pinnacle para el martes (OddsPapi solo trajo Bucaramanga–Santa Fe del 16; API-Football sigue suspendida). Análisis con BetPlay ("@24" + "todo:" por nombres) y ESPN.
- Picks 15-dic: confianza (experimental) City–Bradford más de 8.5 córners @1.34 (76 %); valor Al Hazem más de 2.5 córners @1.58 (66 %). Escalón A reto nuevo = Al Hazem +2.5 córners (20 mil), sin B en rango. Combinada corta 3 patas @2.96 (Al Hazem córners, Stellenbosch–Milford u2.5, City +8.5 córners).
- La soñadora mar–jue NO salió (revisor tumbó Barça −1.5, Kaizer gana, PSG −1.5 y Atlético −1.5 con datos). Mañana (16-dic): soñadora B con miércoles y jueves; para el jueves correr "lista@48" y rutas de Copa del Rey/Coppa/EFL.
- Pendiente liquidar el 16-dic: lo anterior + sombra (Barça −1.5, Kaizer gana, Qadsiah gana, Bradford u3.5 córners; escalera sombra City +8.5 córners y Stellenbosch u2.5) y el miércoles PSG −1.5, Atlético −1.5.
- Lección: el revisor contó mal "más de 2.5" (tomó 3 como fallo). Al darle rachas, escribir ya cuántos pasan la línea (X de N) para que no las recuente.
- Error de precio del 16-dic: Bucaramanga–Santa Fe empate @3.30 vs Pinnacle 31.7 % (+4.6 %). Bucaramanga ganó la ida 0-2.
- Escalera: 1.25–1.34 se usó el 14-dic (Espanyol 1.26): el 15-dic no se permitió otro escalón en ese tramo (regla 17).

## 15-dic (noche): arreglo del bot (aprobado por el usuario)
- Liquidado 15-dic: valor/escalón A Al Hazem +2.5 córners ✅ (3, 1-6); Stellenbosch u2.5 ✅ (0-0); confianza City +8.5 córners ❌ (8: City ganó 5-0 llegando por dentro). Combinada ❌. Sombra: Barça −1.5 ✅ (0-3, el revisor lo tumbó mal), Qadsiah gana ✅, Bradford u3.5 córners ✅, Kaizer gana ❌ (1-1).
- Lección City: en "más córners" de un favorito enorme, si se espera goleada los córners bajan (gana por dentro). Solo con rival que aguante.
- El bot ahora arma su lista de partidos desde BetPlay (src/proximos_bp.py) porque API-Football sigue suspendida y fixtures.csv viene vacío. Si un partido de liga del modelo no aparece en hoy.json, mira en el log "BetPlay → bot: partidos sin emparejar nombres" y agrega el alias en ALIAS_BP.
- OddsPapi ahora incluye "Copas nacionales" (Copa del Rey, Coppa, EFL, KNVB, Pokal, Coupe, Taça, FA Cup). Catálogo curado a mano el 15-dic (versión 5); el cupo sigue siendo ~7 consultas al día.
- La corrida de las 4:23 p. m. del 15-dic se cayó (KeyError 'fecha'): arreglado.

## 16-dic (corrida de la 1:55 a. m.)
- 15-dic ya estaba liquidado (corrida de la noche). Sin reto activo en la base: el reto de Al Hazem del 15-dic no se registró.
- 56 partidos en BetPlay hoy; Pinnacle para 17 (copas + final de Colombia). Goles/1X2 contra Pinnacle: todo entre −2 % y −13 %.
- Picks 16-dic: confianza PSG–Sundowns u4.5 @1.42 (72 %), Liverpool–Bournemouth o24.5 remates @1.44 (70 %, exp.), Palace–Sunderland o22.5 remates @1.38 (70 %, exp.). Valor: Bucaramanga–Santa Fe empate @3.40 (Pinnacle 31.6 %). Escalera (reto nuevo, 20 mil): A PSG u4.5 → B Palace o22.5 remates (alt. Liverpool o24.5 remates). Soñadora B mié–jue 8 patas @19.3 (~3.6 %).
- Pendiente liquidar el 17-dic: todo lo anterior + sombra del 16 (Nassr o2.5, Sundowns +1.5 a puerta, Fiorentina +2.5 córners, Buca–SF +4.5 tarjetas, Richards Bay +2.5 córners, Bournemouth marca). La soñadora se liquida el viernes 18 (patas del jueves: Excelsior '31 marca, Lugano–STVV o2.5).
- Horas en duda (BetPlay vs prensa): Al Feiha–Al Nassr 11:00 vs 12:30; Napoli–Fiorentina 3:00 vs 2:00 p. m.; Excelsior '31–NEC 12:45 vs 11:45 a. m.
- Lección de método: el log "todo:@19" de cuotas_ahora trae TODOS los mercados de todos los partidos del día en una sola corrida (56 partidos, ~8000 líneas, 3 min). Usarlo en vez de rutas por liga. Los mercados de jugador salen sin nombre (inservibles).
- Remates totales (Opta) son buen mercado de escalón: líneas con colchón de 5–8 remates sobre lo esperado y rachas 7/8. Ojo a rotaciones de copa.
- Scripts de esta corrida (scratchpad): parse.py (log → ev.json), model.py/scan.py (Poisson ajustado a Pinnacle sobre todos los mercados de goles), props.py (córners/tarjetas/remates/tiros a puerta con ESPN casa/fuera + binomial negativa + BetPlay sin margen), eq.py, curado.py, build.py, report.py.

## 17-dic (corrida de la 1 a. m.)
- Liquidado 16-dic: confianza 2/3 (PSG u4.5 ✅ 2-0, Liverpool o24.5 remates ✅ 39, Palace o22.5 remates ❌ 17 con suplentes → regla 18). Valor empate Buca–SF ❌ (1-3 a los 90'). Escalón A ✅, B Palace ❌ (alternativa Liverpool ✅). Soñadora B ❌. Sombra 16-dic 5/7 (+1 dudosa: Buca–SF tarjetas, 3 amarillas + 1 roja). Escalera sombra 38/48. Libro del bot: Buca X ❌, Palace u1.5 ✅ (cerradas a mano); Vianense–Mafra 1X sigue pendiente.
- Sin reto activo en la base. Picks 17-dic: confianza Cádiz–Sporting u3.5 @1.32 (74 %), Brann marca @1.38 (70 %). Valor: ninguno. Escalón A (reto nuevo, 20 mil) = Cádiz u3.5 en el tramo 1.25–1.34 (nada sólido en 1.35–1.55 tras el revisor): MAÑANA (18-dic) EL ESCALÓN DEBE SER ≥ 1.35. B opcional: gana Ajax solo si paga 1.50+. Combinada corta 2 patas @1.82.
- Pendiente liquidar el 18-dic: lo anterior + sombra (Freiburg +1.5 goles, Fleetwood–Everton +8.5 córners y Fleetwood +2.5 córners, Ajax gana, Excelsior '31 marca, Al Hilal u8.5 a puerta). La soñadora B (16-dic) ya está perdida; sus patas del jueves (Excelsior '31 marca, Lugano–STVV o2.5) solo para registro.
- Mañana viernes 18: sale la soñadora vie–dom (6–9 patas).
- Lección (Fleetwood): en copas, un equipo de 4.ª categoría en casa contra uno de Premier se repliega: sus córners de liga (League Two, 6.7 a favor) no sirven. Antes de cualquier conteo con un equipo de categoría inferior, buscar sus partidos de ESA copa contra rivales grandes (footballwebpages.co.uk trae córners de la EFL Cup). Vs Arsenal: 2 córners propios con 22 % de posesión.
- Lección (Poisson con favoritos enormes): el Poisson ajustado a 1X2 + totales SUBESTIMA que marque el débil (Ávila: Poisson 29 % vs Pinnacle 40 % en ambos marcan). Para "ambos marcan" y "el débil marca" usar el btts de Pinnacle directo, no el Poisson.
- El Excelsior '31 amateur se emparejó con el Excelsior Rotterdam en ESPN (difflib): datos de props falsos. Alias explícito o excluir.
- Calibración tramo 1.25–1.60: n = 49, 71 % real vs 74 % prometido (−3). Bien.
- Scripts de esta corrida (scratchpad): parse.py, scan.py (Poisson a Pinnacle), props.py/pscan.py/counts.py (ESPN casa/fuera, X de N por línea), build.py/extra.py/armar.py.

## SOÑADORA LARGA 1 (armada el 17-dic, pedido del usuario: ~cuota 1000, 20 patas de 1.25–1.60). Liquidar pata por pata en los reportes del 19, 20 y 21-dic y guardarla en reportes[] como "sonadora_larga".
Vie 18: Frosinone–Lazio Lazio menos de 2.5 goles @1.44 · Telstar–Willem II Willem II marca @1.36 · West Brom–Sheffield Utd Sheffield marca @1.48.
Sáb 19: Brentford–Newcastle menos de 3.5 @1.47 · Derby–Lincoln más de 8.5 córners @1.45 · Hibernian–St Johnstone St Johnstone marca @1.42 · Man City–Hull más de 9.5 córners @1.43 · Motherwell–Dundee menos de 3.5 @1.45 · Wrexham–QPR QPR menos de 1.5 @1.38 · Middlesbrough–Portsmouth Boro menos de 2.5 @1.48 · Charleroi–Genk 1X @1.41 · Barcelona–Real Sociedad Barça menos de 4.5 @1.41.
Dom 20: NEC–ADO menos de 4.5 @1.36 · Cambuur–Groningen más de 2.5 @1.43 · Brighton–Ipswich Brighton más de 1.5 @1.34 · Venezia–Monza menos de 10.5 córners @1.42 · Freiburg–Stuttgart Freiburg menos de 2.5 @1.35 · Go Ahead–Ajax ambos marcan @1.38 · Genoa–Udinese más de 1.5 @1.38 · Union SG–Brujas más de 8.5 córners @1.43.
Cuota total ≈ 1005. Herramienta: workflow sonadora_larga.yml (input hasta=ISO UTC) lista candidatas 1.25–1.60 con prob. sin margen de BetPlay y rachas ESPN en contexto.

## 19-dic (corrida de la 1 a. m.)
- La corrida del 18-dic NO publicó (data.json quedó en el reporte del 17). Esta corrida liquidó el 17: confianza 1/2 (Cádiz u3.5 ✅ 1-1 a los 90' y 2-4 en prórroga; Brann marca ❌ 2-0), combinada ❌, escalón A ✅, B opcional Ajax ❌ (1-2). Sombra 17-dic: Freiburg o1.5 ✅, Excelsior '31 marca ✅, Fleetwood córners ❌ x2, Ajax ❌. Escalera sombra 38/50. Soñadora larga: 0 de 3 el viernes (ya perdida; seguir midiendo patas del 19 y 20). La soñadora vie–dom no salió el 18: salió hoy con sáb+dom (8 patas @23.7, ~3.3 %).
- Sin reto activo en la base. Picks 19-dic: confianza Wrexham–QPR QPR u1.5 @1.38 (70 %), Hibernian u2.5 goles propios @1.36 (70 %). Valor: ninguno (Real Sociedad +2.5 córners bajó a 63 % con el revisor). Escalera: A Dundee United–Kilmarnock +9.5 córners @1.38 (10:00) → B Barcelona u23.5 remates @1.38 (3 p. m.). El tramo 1.25–1.34 NO se usó hoy.
- Pendiente liquidar el 20-dic: todo lo anterior + sombra 19-dic (Leipzig DNB, Tottenham marca, Osasuna–Villarreal u10.5 a puerta, Hibs +4.5 córners, Burnley +3.5 córners, City–Hull +9.5 córners, St Mirren 1X) y las patas del sábado de la soñadora (Swansea, Leverkusen, Derby–Lincoln +8.5 córners, Real Sociedad +2.5 córners) y de la soñadora larga.
- LECCIÓN (Leipzig–Dortmund): hoy.json puede traer el MISMO partido dos veces con Pinnacle distinto (Leipzig 1.75 vs 2.23). Antes de usar Pinnacle, revisa duplicados por betplay.id; si difieren > 3 puntos en el 1X2, usa la previa más reciente (Smarkets/bet365) como desempate. errores.json marcó Dortmund DNB +17 % por ese precio viejo.
- Método rápido de esta corrida (scratchpad): parse.py (log "todo:@23" → ev.json, 279 partidos/37.800 líneas), props.py (córners/remates/a puerta con espn_partidos.json: últimos 8 casa/fuera, X de N por línea, binomial negativa promediada con BetPlay), scan.py (Poisson a Pinnacle sobre mercados embebidos de hoy.json), build.py/final.py. Tres agentes de investigación en paralelo (sáb Escocia/Championship, sáb grandes ligas, domingo) + revisor: ~25 min.

## 20-dic (corrida de la 1 a. m.)
- Liquidado 19-dic: confianza 2/2 (QPR u1.5 ✅ 2-1, Hibs u2.5 ✅ 2-2). Escalón A Dundee Utd–Kilmarnock o9.5 córners ✅ (11), B Barça u23.5 remates ✅ (20 ESPN). Soñadora sáb–dom ❌ (Swansea 1-1). Sombra 19-dic 5/7. Escalera sombra 42/54. Soñadora larga sábado 6/9 patas.
- Sin reto activo en la base. 176 partidos con mercados en BetPlay; Pinnacle para 38. Goles/1X2: todo entre −3 % y −6 %.
- Picks 20-dic (confianza, exp.): Darmstadt–Fürth o8.5 córners @1.37 (76 %), PSV u10.5 a puerta @1.45 (72 %), Castellón u7.5 córners @1.37 (80 %). Valor: ninguno. Escalera (reto nuevo 20 mil): A Darmstadt o8.5 córners 7:30 a. m. → B Castellón u7.5 córners 3:00 p. m. (27.4 mil). Combinada corta A×B @1.88. Sin soñadora (la próxima, mar–jue, sale el martes 22).
- Pendiente liquidar el 21-dic: lo anterior + sombra 20-dic (Madrid u21.5 remates, Arsenal o4.5 córners, Brighton gana, Celtic u20.5 remates, USG–Brujas o8.5 córners) + patas del domingo de la soñadora larga (NEC–ADO u4.5, Cambuur–Groningen o2.5, Brighton o1.5, Venezia–Monza u10.5 córners, Freiburg u2.5, Go Ahead–Ajax ambos marcan, Genoa–Udinese o1.5, USG–Brujas o8.5 córners).
- LECCIÓN (remates de un grande): el promedio simple casa/fuera daba 92 % a Madrid menos de 21.5 remates, pero el Depor en casa concedió 25 y 23 a Athletic y Barça. En remates/córners de un equipo grande, mira lo que concede el rival CONTRA equipos de arriba, no su media general.
- LECCIÓN (datos): las amarillas de ESPN en Serie A salen bajísimas (Torino–Cagliari μ 1.5 tarjetas): no usar el escáner de tarjetas en Serie A. El escáner de props empareja mal algunos nombres (Deportivo → Deportivo Cuenca, Nancy → Annecy): revisar H/A antes de usar.
- Scripts (scratchpad, se pierden): parse.py (log todo:@24 → ev.json), props.py (ESPN casa/fuera + binomial negativa + BetPlay sin margen; maneja "Total Cards - Equipo"), scan.py (Poisson vectorizado con numpy ajustado a Pinnacle), build.py (partidos[] y otros_partidos), final.py.

## 21-dic (corrida de la 1 a. m.)
- Liquidado 20-dic: confianza 2/3 (Darmstadt o8.5 córners ✅ 9, PSV u10.5 a puerta ✅ 4, Castellón u7.5 córners ❌ 10). Escalón A ✅ (20 → 27.4 mil), B Castellón ❌; combinada ❌. Sombra 20-dic 4/7 (Madrid u21.5 remates ✅ 14, Brighton ✅, USG–Brujas o8.5 ✅ 9, Celta–Atleti o22.5 remates ✅ 30; Arsenal o4.5 córners ❌ 4, Celtic u20.5 remates ❌ 21, Getafe o3.5 a puerta ❌ 2). Soñadora larga: domingo 7/8 (13/20 en total).
- LECCIÓN (Castellón): el "lo que lo puede tumbar" (Granada se encierra) era el escenario probable y pasó (10 córners del líder, 1 del rival). REGLA: ningún "menos córners" de un equipo que es favorito claro cuando el rival viene de una goleada o puede encerrarse; si el riesgo escrito es el guion probable, el pick no sale.
- Lunes con poco: 29 partidos en BetPlay, Pinnacle para 5. Goles/1X2 entre −2 % y −6 %. Error de cuota: solo Kocaelispor @7.0 (+7 %, cola).
- Picks 21-dic (confianza, exp.): Chelsea–Villa o24.5 remates @1.37 (74 %), Rio Ave–Benfica u12.5 córners @1.32 (76 %), Athletic o4.5 córners @1.43 (71 %). Valor: ninguno. Escalera (sin reto activo, 20 mil): A Chelsea o24.5 remates (3 p. m.); alternativa misma hora Athletic o4.5 córners. Combinada corta Rio Ave u12.5 × Chelsea o24.5 @1.81. Mañana martes: sale la soñadora mar–jue.
- Pendiente liquidar el 22-dic: lo anterior + sombra 21-dic (Al Riyadh o1.5 a puerta, Rio Ave u11.5 córners, Celta B u11.5 córners, Famalicão o2.5 córners, Chelsea u6.5 tarjetas).
- Método: parse.py (log "todo:@24" → ev.json), props.py (ESPN casa/fuera + binomial negativa + BetPlay sin margen), scan.py (Poisson a Pinnacle), series.py (últimos 8 casa/fuera), build.py (liquida + partidos + otros + reporte). 3 investigadores en paralelo + 1 revisor. Para publicar: Artifact read sin path, leer TODO el HTML y publicar ese archivo con files {data.json}.

## 22-dic (corrida de la 1 a. m.)
- Liquidado 21-dic: confianza 3/3 (Chelsea–Villa o24.5 remates ✅ 27, Rio Ave–Benfica u12.5 córners ✅ 8, Athletic o4.5 córners ✅ 5). Escalón A ✅ (20 → 27.4 mil, sin reto en la base), alternativa ✅, combinada corta ✅. Sombra 21-dic 3/4 + 1 dudosa (Chelsea u6.5 tarjetas: 5 amarillas + 1 roja).
- Martes flojo: 33 partidos en BetPlay, Pinnacle solo para Braga y Sporting. Supercoppa: Inter–Lazio es FINAL única en San Siro (no semifinal en Arabia), con prórroga.
- Picks 22-dic: confianza Braga–Viseu u11.5 córners @1.38 (72 %) = escalón A (reto nuevo 20 mil). Sin B (Estoril +1.5 a puerta @1.33 quedó en 68 %). Valor: ninguno (Lazio +3.5 córners bajó a 57 % con el revisor). Soñadora mar–mié 8 patas @15.2 (~3.6 %): Braga u11.5 córners, Estoril +1.5 a puerta, Lazio +3.5 córners, Prachuap gana, Berkane gana, PAOK–Larissa o2.5, Olympiakos–AEK u3.5, FAR gana. Liquidarla el jueves 24.
- Pendiente liquidar el 23-dic: lo anterior + sombra 22-dic (Lazio +3.5 córners, Estoril +1.5 a puerta, Inter–Lazio o8.5 córners, Abu Qir–Wadi Degla u2.5, Konyaspor gana).
- ERROR DE LECTURA (otra vez, 22-dic): al pasarle datos a un investigador copié a mano las columnas de eq.py y en las filas 'A' tomé la cifra del rival. eq.py imprime SIEMPRE propio/rival (ya invierte las filas de visitante); no volver a invertir a mano. Mejor: pegar la salida cruda de eq.py al agente.
- eq.py: "Braga" por subcadena también agarra a Red Bull Bragantino; usar "=Braga" (nombre exacto).
- Horas de Marruecos en BetPlay (lista) salían 1 hora tarde según el revisor (Berkane 10:00 a. m., FAR 2:00 p. m.): verificar con lematin.

## 23-dic (corrida de la 1 a. m.)
- Liquidado 22-dic: confianza 0/1 (Braga–Viseu u11.5 córners ❌ 15, 3-2), escalón A ❌, soñadora mar–mié ❌. Sombra 22-dic 6/6 confirmados ✅ (Lazio +3.5 córners, Estoril +1.5 a puerta, Inter–Lazio o8.5 córners, Konyaspor, Sporting, Mansfield +4.5 córners); Abu Qir–Wadi Degla sin marcador. Lección: el pick publicado era el que más se alejaba del mercado (72 vs 66): P1 ya lo impide.
- resultados_hoy.yml fallaba (src.datos importa pandas): arreglado instalando pandas.
- Sin Pinnacle (hoy.json vacío: miércoles sin ligas del modelo). Base = BetPlay sin margen. Picks 23-dic: del día Alajuelense–Cartaginés u3.5 @1.28 (77.5 %) = escalón A (reto nuevo 20 mil, sin B). Seguimiento: Arbroath–Inverness u10.5 córners @1.47, Ayr–Morton u11.5 @1.44. Con ventaja: ninguno. Sin soñadora (la mar–mié ya salió).
- Primer archivo de picks_entrada (P5): 2026-12-23.json (betplay_id null: cierre.py lo busca por nombre). Los picks del 22-dic no se registraron.
- Pendiente liquidar el 24-dic: lo anterior + sombra 23-dic (Olympiakos–AEK u3.5 @1.28, PAOK–Larissa u4.5 @1.28, Al Ahli–Al Nassr o2.5 @1.40, FAR–Tiznit u3.5 @1.29, Berkane gana @1.40, Pyramids gana @1.54). Libro del bot: 5 de copas (16–19 dic) siguen sin liquidar.
- Horas de Marruecos: desde el 20-sep Marruecos está en GMT; BetPlay estaba bien hoy (Berkane 11:00, FAR 3:00 p. m.).
- Método: parse.py (log todo:@24 → ev.json; esta vez solo 65 partidos y ~9 mercados en la mayoría), eq.py, 3 investigadores en paralelo + revisor.

## 24-dic (corrida de la 1 a. m.)
- Liquidado 23-dic: del día 1/1 (Alajuelense–Cartaginés u3.5 ✅ 1-0), escalón ✅ (20 → 25.6 mil, sin reto en la base). Seguimiento "menos córners" totales 0/2 (Arbroath 11, Ayr 12: los dos por el favorito volcado). Sombra: Olympiakos–AEK u3.5 ✅, Al Ahli–Al Nassr o2.5 ✅ (2-2). Libro del bot: las 5 de copas liquidadas a mano (3 ganadas).
- CLV ROTO Y ARREGLADO: cierre.yml (cron cada 30 min) en la práctica corre cada 4–5 h en GitHub; con VENTANA_MIN = 90 ningún pick tenía foto de cierre. Subí la ventana a 360 min, guardo horas_antes_cierre y marco "sin cierre" los que empezaron sin foto. Si sigue sin fotos, disparar cierre.yml a mano cerca de los partidos o mover el cierre a un servicio externo (decisión del usuario).
- Nochebuena: 26 partidos en BetPlay, ninguno con córners/remates/tarjetas, margen ~10 % en todo, sin Pinnacle. Picks 24-dic (del día, sin ventaja): Ceramica–Al Ahly u3.5 @1.26 (74.4 %), Dodoma–Yanga u3.5 @1.35 (72 %, = escalón), Raja–Wydad u2.5 @1.45 (66.7 %). Revisor tumbó Al-Ittihad–ZED u2.5.
- Pendiente liquidar el 25-dic: lo anterior + sombra 24-dic (Al-Ittihad–ZED u2.5, Göztepe gana, Al Ahly DNB, Trabzon o3.5, Beşiktaş u6.5, Ratchaburi DNB).
- Türkiye Kupası 2026-27: la 5.ª ronda es eliminatoria a partido único (no grupos). Çorum FK está en Süper Lig.

## 25-dic (corrida de la 1 a. m., Navidad)
- Liquidado 24-dic: del día 0/3 (Ceramica–Al Ahly 2-2, Dodoma–Yanga 0-5, Raja–Wydad 3-2), escalón ❌ (Dodoma). Sombra 24-dic: Al-Ittihad–ZED u2.5 ✅ 2-0, Trabzon o3.5 ✅ 4-1, Beşiktaş u6.5 ✅ 5-0, Ratchaburi DNB ✅ 2-3, Göztepe ❌ (0-0 a los 90'), Al Ahly DNB nula.
- SOSPECHA (1 caso, no regla): no sumar puntos al "menos goles" cuando el favorito goleó en sus últimos 3 (Yanga 7-0 → 0-5 a Dodoma).
- CLV (clv_resumen 24-dic): del día n=3, ev_cierre −8.6 %; escalón n=1, −11.2 %; Total Goals n=4, −9.3 %.
- Navidad: 31 partidos en BetPlay (solo goles/resultado), sin Pinnacle, margen ~10 %. Picks 25-dic (del día, sin ventaja): Delta United–Mansoura o1.5 @1.35 (72.7 %, = escalón A, reto nuevo 20 mil), Hetten marca @1.30 (73 %), Mudhar–Afief o1.5 @1.28 (76.5 %). Escalón B Baish–Al-Safa u3.5 @1.32 (72 %). Soñadora vie–dom 7 patas del sábado con Pinnacle @24.3 (~4.1 %): Stoke u2.5, Celtic u4.5, Liverpool gana en Hull, La Louvière o1.5, Portsmouth gana, Lincoln u2.5, Union SG gana. Liquidarla el domingo 27.
- Pendiente liquidar el 26-dic: lo anterior + sombra 25-dic (USMA–MCA u2.5 @1.50, Mudhar DNB @1.37, Al-Sahel u3.5 @1.25, Singida o1.5 @1.32, Netanya u4.5 @1.34).
- Kawkab–FUS Rabat: BetPlay 16:00 UTC vs prensa 20:00 GMT (sin resolver).
- Fuente útil para Arabia 2.ª: betexplorer.com/football/saudi-arabia/division-2/results/ (horas en CET). Egipto 2.ª: futbol24 + footballpredictions.ai ("Delta United" = "Mega Sport").
- Scripts (scratchpad): parse.py (log todo:@24 → ev.json), scan.py (BetPlay sin margen potencia, todos los mercados), scanp.py (Pinnacle de hoy.json vs mercados embebidos de BetPlay para la soñadora), build.py.

## 26-dic (corrida de la 1 a. m., Boxing Day)
- Liquidado 25-dic: del día 3/3 (Delta 0-2 Mansoura, Hetten 2-1, Mudhar 1-1), escalón A ✅ (20 → 27 mil), B Baish–Al-Safa u3.5 ❌ 3-3. Sombra 25-dic 5/5 + 1 nula (USMA–MCA u2.5 ✅, Al-Sahel u3.5 ✅, Singida o1.5 ✅, Netanya u4.5 ✅, Hetten u3.5 ✅; Mudhar DNB nula).
- 164 partidos en BetPlay, 28 con Pinnacle. Con ventaja: ninguno (máx. +2.2 %). Picks 26-dic (del día): Sheffield–Boro u3.5 @1.36 (72.5 %) = escalón A, Lincoln–WBA u3.5 @1.26 (79.3 %) = B, La Louvière–Beveren o1.5 @1.27 (78.6 %) = C. Seguimiento: Everton–Sunderland o23.5 remates @1.32, Ipswich–Brentford u11.5 córners @1.41.
- Pendiente liquidar el 27-dic: lo anterior + soñadora vie–dom (7 patas del sábado) + sombra 26-dic (St Johnstone gana @2.55, Cercle gana @2.80, Lincoln u2.5 @1.73, Kilmarnock u4.5 @1.30, Fulham u1.5 propios @1.36, Hull marca @1.45, Celtic–Motherwell o9.5 a puerta @1.38).
- LECCIÓN DE MÉTODO: el Poisson ajustado a Pinnacle inventó ventajas en 1X2 y ambos marcan (St Johnstone +4.9 %, Lincoln BTTS no +3.6 %) que con el precio DIRECTO de Pinnacle (potencia) eran +2 %. En 1X2, totales de líneas que Pinnacle publica y ambos marcan, usa siempre el precio directo; el Poisson solo para mercados que Pinnacle no da (goles por equipo, DNB).
- Script nuevo (scratchpad): scan.py (Poisson + override directo de Pinnacle), props.py (ESPN casa/fuera + encoger_racha/prob_final), build.py, final.py. ESPN: "Bolton" → Bolton Wanderers, "Brighton" → Brighton & Hove Albion (difflib emparejaba Bologna); Beveren no tiene datos de Pro League en ESPN.

## 27-dic (corrida de la 1 a. m.)
- Liquidado 26-dic: del día 2/3 (Sheffield–Boro u3.5 ✅ 1-0, Lincoln–WBA u3.5 ✅ 0-0, La Louvière–Beveren o1.5 ❌ 0-1). Escalera A ✅ B ✅ (20 → 34.3 mil), C ❌ (sin reto en la base). Seguimiento 2/2 (Everton–Sunderland o23.5 remates ✅ 29, Ipswich–Brentford u11.5 córners ✅ 5). Soñadora vie–dom ❌ (3/7). Sombra 26-dic 4/7 (en el CSV). Libro del bot: 3 del sábado liquidadas a mano (2 ganadas).
- Domingo: 57 partidos en BetPlay, 9 con Pinnacle. Con ventaja: ninguno (máx. Mechelen X +3 %). Picks 27-dic (del día): Genk–Lommel u4.5 @1.36 (73.2 %) = escalón A (reto nuevo 20 mil) → B gana Arsenal en Palace @1.38 (70.2 %). Seguimiento: Gent–Antwerp o7.5 a puerta @1.30, Palace–Arsenal u11.5 córners @1.35.
- Pendiente liquidar el 28-dic: lo anterior + sombra 27-dic (Hibs u1.5, Mechelen u3.5, Chelsea DNB, Mechelen X, Santa Clara DNB, gana Hearts) + libro del bot (Palace–Arsenal u2.5 @2.40).
- espn_partidos.json venía del 22-dic (sin la jornada del 26): sumé a mano el log de resultados_hoy en el script de props.
- Scripts (scratchpad): parse.py (log todo:@24 → ev.json con quitar_margen potencia), scan.py (Pinnacle directo vs BetPlay), pois.py (goles por equipo), props.py (ESPN casa/fuera + encoger_racha/prob_final), build.py.

## 28-dic (corrida de la 1 a. m.)
- Liquidado 27-dic: del día 1/2 (Genk–Lommel u4.5 ✅ 0-1, gana Arsenal ❌ 1-1). Escalón A ✅ (20 → 27.2 mil), B ❌ (sin reto en la base). Seguimiento 2/2 (Gent–Antwerp o7.5 a puerta ✅ 10, Palace–Arsenal u11.5 córners ✅ 10). Sombra 27-dic 5/6 (solo Mechelen X ❌). Libro del bot: Palace–Arsenal u2.5 @2.40 liquidada a mano ✅.
- Lunes corto: 53 partidos en BetPlay, Pinnacle solo para 3 (Liga Portugal). Con ventaja: ninguno. Picks 28-dic: del día Porto–Nacional u4.5 @1.37 (69.8 %) = escalón A (reto nuevo 20 mil), sin B. Seguimiento: Marítimo–Braga u10.5 córners @1.33. Revisor bajó Arouca u1.5 propios de 73 a 71 % por el cara a cara (Gil Vicente 0 victorias en 19): fuera.
- errores.json: Benfica–Sporting (29-dic) emparejado con "SL Benfica B - Sporting CP B" → +32 % falso. El filtro de filiales (EXCLUIR_KAMBI) no atrapa " B " al final del nombre. Pendiente arreglar en el código; mientras, ignorar errores con betplay_nombre que tenga " B ".
- Pendiente liquidar el 29-dic: lo anterior + sombra 28-dic (Arouca u1.5 @1.30, Gil–Arouca u3.5 @1.24, Marítimo–Braga o1.5 @1.23 y u3.5 @1.30).
- Mañana martes 29: sale la soñadora mar–jue (Benfica–Sporting, Premier, Championship, Liga 1/2).
- Scripts (scratchpad): parse.py (log todo:@24 → ev.json), pois.py, eq.py (ESPN partido a partido, propio/rival), build.py + rep.py (liquida, partidos[], otros_partidos[] y reporte).

## 29-dic (corrida de la 1 a. m.)
- Liquidado 28-dic: del día 1/1 (Porto–Nacional u4.5 ✅ 3-1), escalón ✅ (20 → 27.4 mil, sin reto en la base), seguimiento 1/1 (Marítimo–Braga u10.5 córners ✅ 7). Sombra 28-dic 4/4.
- 77 partidos en BetPlay, 20 con Pinnacle. Con ventaja: ninguno (máx. Millwall DNB +0.2 %). Picks 29-dic (del día): WBA–Preston u3.5 @1.40 (69.8 %) = escalón (27.4 mil), Millwall 1X @1.28 (76 % tras revisor), Birmingham–Cardiff ambos marcan @1.40 (70.4 %). Seguimiento: Spurs–Brighton o24.5 remates @1.36 (66 %), Millwall–Portsmouth u9.5 a puerta @1.29. Soñadora mar–jue 8 patas @14.55 (~6 %); el revisor tumbó la novena (Falkirk X2). Liquidarla el jueves 31.
- Pendiente liquidar el 30-dic: lo anterior + patas del martes de la soñadora + sombra 29-dic (Leeds DNB, Boro u4.5, Benfica–Sporting o5.5 tarjetas, Millwall DNB, Wrexham DNB, Derby u3.5).
- P9 aplicado: Tottenham–Brighton con dos Pinnacle (3.32 y 2.82); el mercado inglés pone a Brighton favorito. errores.json vuelve a emparejar Benfica–Sporting con los equipos B (el libro del bot apostó Benfica DNB @1.68 en el partido B): sigue pendiente arreglar EXCLUIR_KAMBI para " B" al final.
- espn_partidos.json sigue en el 22-dic: sumé en props.py los logs de resultados_hoy del 26, 27 y 28-dic (archivos res_AAAAMMDD.txt).
- Scripts (scratchpad): parse.py (log todo:@24 → ev.json), scan.py (Pinnacle directo vs log BetPlay), scanp.py (Pinnacle vs mercados de hoy.json, día dado), props.py (ESPN + logs de resultados, encoger_racha/prob_final), build.py (liquida, reporte, partidos[], otros_partidos[]).

## 30-dic (corrida de la 1 a. m.)
- Liquidado 29-dic: del día 2/3 (Millwall 1X ✅ 4-2, Birmingham–Cardiff ambos marcan ✅ 3-4, WBA–Preston u3.5 ❌ 0-6). Escalón ❌ (27.4 mil perdidos; reto nuevo en 20 mil). Seguimiento 1/2 (Spurs–Brighton o24.5 remates ✅ 26; Millwall u9.5 a puerta ❌ 12). Soñadora mar–jue ❌ (Wrexham 0-1 Blackburn). Sombra 29-dic 4/6. Libro del bot: 4 del martes liquidadas a mano (1 ganada).
- 62 partidos en BetPlay, 17 con Pinnacle (Premier, Escocia, Estoril). Con ventaja: ninguno. Picks 30-dic (del día): Rangers–Dundee u4.5 @1.42 (70.3 %) = escalón (reto nuevo 20 mil), Aberdeen–Motherwell u3.5 @1.46 (67.5 %). Seguimiento: Man United–Sunderland o25.5 remates @1.29, Newcastle–Forest u10.5 a puerta @1.32. Revisor: Rangers a 64–65 % por la seguidilla de partidos de 5 goles; se dejó en Pinnacle (P1: goles w = 0) con aviso.
- P9: Fulham–Arsenal con dos Pinnacle de goles (o2.5 1.95 vs 1.78). Sin soñadora (la próxima, vie–dom, el viernes 1-ene).
- clv_resumen: Double Chance n = 1 con ev_cierre −50 % (Millwall 1X @1.28): casi seguro emparejamiento malo de la selección en cierre.py (OT_ONE_OR_CROSS); revisar antes de usarlo.
- Pendiente liquidar el 31-dic: lo anterior + patas del miércoles de la soñadora mar–jue (Rangers u4.5, Aberdeen u3.5, Fulham–Arsenal u3.5; ya perdida) + sombra 30-dic (Ipswich u3.5, Hibs u3.5, Villa u4.5, Palace marca, Fulham u3.5; escalera sombra Aberdeen u3.5) + libro del bot (Fulham u2.5 @2.08, gana Falkirk @3.60).
- espn_partidos.json sigue en el 22-dic: props.py sumó los logs de resultados_hoy del 26 al 29-dic (eng.1, sco.1, por.1).
- Scripts (scratchpad): parse.py (log todo:@24 → ev.json), scan.py (Pinnacle directo + Poisson vs BetPlay), props.py (ESPN + logs, encoger_racha/prob_final), build.py (liquida, reporte, partidos[], otros_partidos[]).

## 31-dic (corrida de la 1 a. m.)
- Liquidado 30-dic: del día 2/2 (Rangers–Dundee u4.5 ✅ 3-0, Aberdeen–Motherwell u3.5 ✅ 1-1). Escalón ✅ (20 → 28.4 mil, sin reto en la base). Seguimiento 0/2 (Man United–Sunderland o25.5 remates ❌ 15 según ESPN; Newcastle–Forest u10.5 a puerta ❌ 17). Sombra 30-dic 3/6 (los descartes P4 de Chelsea y Villa acertaron en descartar). Libro del bot: Fulham u2.5 ❌ y Falkirk ❌ liquidadas a mano.
- Fin de año: solo 18 partidos en BetPlay (A-League, Arabia, copas de Egipto y Portugal, Gales, Jamaica, final de la Copa del Emperador). Pinnacle solo para Felgueiras–Estrela. Margen 9–12 %. Con ventaja: ninguno.
- Picks 31-dic (del día, sin ventaja): Al Hazem marca @1.32 (70.5 %) = escalón A (28.4 mil) → B Portmore–Arnett u3.5 @1.36 (69.6 %, 37.5 mil); Adelaide marca @1.27 (72 %). Seguimiento: Auckland–Adelaide u12.5 córners @1.28, Central Coast–City u10.5 a puerta @1.42.
- Pendiente liquidar el 1-ene: lo anterior + sombra 31-dic (Pyramids gana, Doqarah u3.5, Kashima–Gamba u3.5, Felgueiras o1.5, Al Kholood–Al Hazem u3.5). El viernes 1-ene sale la soñadora vie–dom. errores.json ya marca Southampton gana @2.12 (+5.2 %) para el 1-ene.
- ERROR DE LECTURA (otra vez): eq.py imprime goles propio-rival, pero al resumirle los datos al investigador escribí "2-1 en Sydney" como victoria de Adelaide cuando era derrota (1-2). Pegar la salida cruda de eq.py a los agentes, sin reescribirla.
- Tivoli Gardens: BetPlay dice vs Tru Juice; el Jamaica Observer dice vs Treasure Beach. Marcado "verificar".
- Scripts (scratchpad, se pierden): parse.py (log "todo:@24" → ev.json), scan.py (BetPlay sin margen potencia), eq.py, props.py (encoger_racha/prob_final con espn_partidos.json), build.py.

## 1-ene-2027 (corrida de la 1 a. m.)
- diario.yml falló (ZeroDivisionError en analisis.recomendar: cuota_minima con prob 0). Arreglado con max(p, 0.001), commit y nueva corrida OK.
- Liquidado 31-dic: del día 3/3 (Al Hazem marca ✅ 1-3, Portmore–Arnett u3.5 ✅ 1-0 según scores24, Adelaide marca ✅ 1-2). Escalones A ✅ y B ✅ (20 → 28.4 → 37.5 → 51.0 mil, sin reto en la base). Seguimiento 1/2 (Auckland–Adelaide u12.5 córners ✅ 6; CCM–City u10.5 a puerta ❌ 12). Sombra: Al Kholood–Al Hazem u3.5 ❌ (descarte P4 acertado); Pyramids, Doqarah, Felgueiras y Kashima–Gamba sin confirmar.
- 54 partidos en BetPlay (Championship, Liga 1/2, Leeds–Everton, Arabia, Egipto, Gales, Etiopía...), Pinnacle para 13. Con ventaja: ninguno. Picks 1-ene (del día): Burnley–Sheffield X2 @1.38 (70.6 %) = escalón (51.0 mil), Wrexham–Bolton u3.5 @1.33 (72.5 % tras revisor), Boro–Preston u4.5 @1.27 (78.5 %). Seguimiento: Leeds–Everton u9.5 a puerta @1.34, Birmingham–Portsmouth u12.5 córners @1.26. Soñadora vie–dom (8 patas del viernes, @19.4, 3.6 %): el revisor tumbó Swansea gana (dato falso) y Wrexham u2.5. Se puede sumar una soñadora B el sábado con partidos de sáb–dom.
- Errores de precio: Preston @11 (+14 %, cola) y Lincoln @5.30 (+5.7 %): solo aviso.
- Pendiente liquidar el 2-ene: lo anterior + sombra 1-ene (Millwall u3.5, Birmingham u3.5, Leeds u3.5, WBA u3.5) + sombra 31-dic sin confirmar + libro del bot (Southampton @2.12, Millwall @3.70).
- espn_partidos.json sigue en el 22-dic: sumé logs de resultados_hoy del 26 al 31-dic (eng.1–4, sco.1, ksa.1, aus.1). El slug de la Copa del Emperador no es jpn.emperors_cup (no devolvió nada).
- Scripts (scratchpad, se pierden): parse.py (log "todo:@24" → ev.json, potencia; ojo: doble oportunidad sale mal ahí, calcularla desde el 1X2), scan.py (Pinnacle potencia vs BetPlay), eq.py (ESPN + logs, filtro @slug para no mezclar Everton de Chile), props.py, build.py.

## 2-ene-2027 (corrida de la 1 a. m.)
- Liquidado 1-ene: del día 1/3 (Wrexham–Bolton u3.5 ✅ 1-2; Burnley–Sheffield X2 ❌ 4-2; Boro–Preston u4.5 ❌ 7-1). Escalón ❌ (51.0 mil perdidos; reto nuevo en 20 mil). Seguimiento 2/2 (Leeds–Everton u9.5 a puerta ✅ 8; Birmingham–Portsmouth u12.5 córners ✅ 9). Soñadora vie ❌ (4/8). Sombra 1-ene 4/6 en el CSV. Libro del bot: Southampton @2.12 ✅ y Millwall @3.75 ✅ liquidadas a mano.
- ARREGLO: espn.yml fallaba desde el 22-dic (src.espn importa src.datos → pandas, y el flujo solo instalaba requests). Agregado pandas y recargado desde el 20-dic: espn_partidos.json ya llega al 2-ene. Ya no hace falta sumar logs de resultados_hoy a mano en props.py.
- clv_resumen: Double Chance n = 5 con ev_cierre −52 %: sigue el bug de cierre.py con OT_CROSS_OR_TWO / OT_ONE_OR_CROSS (pendiente arreglar).
- 166 partidos en BetPlay, 24 con Pinnacle (Premier, LaLiga, Serie A, Ligue 1, Escocia). Con ventaja: ninguno (Arsenal–Ipswich BTTS no +3.6 %). Picks 2-ene (del día): Torino–Venezia u3.5 @1.30 (75.9 %), Hearts gana @1.36 (73.5 %) = escalón A (reto nuevo 20 mil), Monza–Milan u3.5 @1.38 (71.4 %) = escalón B 2:45 p. m. Seguimiento: Torino–Venezia u30.5 remates @1.37, Sunderland–Hull u26.5 remates @1.41, Monza–Milan u10.5 córners @1.33. Soñadora B vie–dom 8 patas @14.62 (6.4 %). Revisor tumbó Motherwell–St Johnstone u3.5 (St Johnstone 4+ goles en 4 de 5 fuera).
- Pendiente liquidar el 3-ene: todo lo anterior + soñadora B + sombra 2-ene (Motherwell u3.5, Lorient u3.5, Brighton DNB, Arsenal BTTS no, Hearts u4.5, Roma BTTS sí).
- Scripts (scratchpad, se pierden): parse.py (log todo:@24, columna de mercado de 56 caracteres SIN espacio inicial tras quitar la marca de hora), scan.py (Pinnacle directo + Poisson sobre mercados embebidos de hoy.json; filtra "Total Goals by X - 1st/2nd Half"), props.py (ESPN casa/fuera últimos 8 + encoger_racha/prob_final), build.py (liquida, reporte, picks_entrada, partidos[], otros_partidos[]).
