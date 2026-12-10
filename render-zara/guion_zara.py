# Guion "Cómo funciona Zara por dentro" en formato PLANOS (estilo mixto: fotos reales + 3D + dibujos).
# Texto verificado con fuentes (videos/zara-tiendas-ropa/guion-zara.md). OK de Tono 10-12-2026.
P = lambda e, texto, **kw: dict(e=e, texto=texto, **kw)

PLANOS = [
 # 1 Gancho
 P('escaparate', 'Si entras en un Zara un martes y vuelves el viernes, la tienda ya *no es la misma*.', cap='Cada cuánto saca Zara ropa nueva'),
 P('camion_llega', 'Zara no espera a la temporada: recibe ropa nueva *dos veces por semana*.'),
 P('trastienda_intro', 'Hoy vemos cómo lo hace, qué pasa en la *trastienda*,'),
 P('pistola_intro', 'cómo cuentan la ropa *sin tocarla*,'),
 P('trucos_intro', 'y qué trucos usan las tiendas de ropa para que compres *más*.'),
 # 2 Dos temporadas
 P('dos_temporadas', 'La moda de siempre funcionaba con *dos temporadas* al año:'),
 P('pv_oi', 'primavera-verano y *otoño-invierno*.'),
 P('de_golpe', 'Se diseñaba con muchos meses de antelación y se fabricaba todo *de golpe*.'),
 P('poco_a_poco', 'Zara hace lo contrario: va sacando prendas nuevas *poco a poco*, todo el año.'),
 P('dos_semana', 'Sus tiendas reciben camiones *dos veces por semana*.'),
 P('cuatro_madrid', 'En dos mil veintitrés probó a llevarlos *cuatro veces* en algunas tiendas de Madrid.'),
 # 3 De la idea a la percha
 P('disenadores', 'En Inditex, la empresa de Zara, trabajan más de *setecientos diseñadores*.', cap='De la idea a la percha en tres semanas'),
 P('tres_semanas', 'Una prenda nueva puede pasar del boceto a la tienda en *menos de tres semanas*.'),
 P('cerca', '¿Cómo? Porque mucha ropa se fabrica *cerca*: en España, Portugal, Marruecos y Turquía.'),
 P('poca', 'Y porque se fabrica *poca*: de algunos modelos se lanzan como mucho *doce mil* unidades.'),
 P('repone', 'Si se vende bien, se repone en unas tres semanas. Si no, se deja de *hacer*.'),
 P('ya_vendre', 'Por eso pasa algo que seguro conoces: ves algo que te gusta, piensas "ya vendré"…'),
 P('ya_no_esta', 'y cuando vuelves, *ya no está*.'),
 # 4 Trastienda
 P('almacen', 'Detrás de cada tienda hay un *almacén*. Es lo que nunca ves.', cap='Qué pasa en la trastienda'),
 P('centros', 'Los camiones salen de los centros logísticos de Inditex en España y llegan a las *tiendas*.'),
 P('colgadas', 'Las prendas llegan colgadas o en cajas, y los dependientes las pasan a la *sala*.'),
 P('venta_aviso', 'Cuando alguien compra una camiseta, la caja no solo cobra: avisa de que hay que *reponerla*.'),
 P('movil_tallas', 'Y desde dos mil veinticinco, en algunas tiendas, el dependiente puede mirar en su móvil qué tallas quedan y pedirlas al almacén *sin moverse*.'),
 P('exactamente', 'Pero para que todo eso funcione, la tienda tiene que saber *exactamente* qué prendas tiene.'),
 P('entra_pistola', 'Y ahí entra la *pistola*.'),
 # 5 Pistolas de inventario
 P('cuarenta', 'Antes, *cuarenta personas* tardaban *cinco horas* en contar un Zara.', cap='Cómo funcionan las pistolas de inventario'),
 P('wsj', 'Lo contó el Wall Street Journal en dos mil catorce.'),
 P('seis_meses', 'Contar ropa a mano es lento, y se hacía cada *seis meses*.'),
 P('r_diez', 'Con las pistolas de radiofrecuencia, *diez personas* lo hacían en la mitad de tiempo.'),
 P('seis_semanas', 'Y ya se podía contar *cada seis semanas*.'),
 P('r_chip_oculto', 'El truco está en un *chip* escondido en la etiqueta o en la alarma de la prenda.'),
 P('barras', 'Con el código de barras hay que ver la etiqueta y leerla *una a una*.'),
 P('r_sin_ver', 'El chip no: la pistola lo lee *sin verlo*, a través de la ropa, y *muchos a la vez*.'),
 # 6 El chip (3D)
 P('c_pila', 'Ese chip *no lleva pila*.', cap='Cómo funciona el chip de la ropa'),
 P('c_antena', 'Va pegado a una antena plana, muy *fina*.'),
 P('c_ondas', 'La pistola emite *ondas de radio*. La antena del chip recoge un poco de esa energía…'),
 P('c_contesta', 'y con ella el chip se enciende un instante y *contesta* con su número.'),
 P('c_numero', 'Ese número es *único*: dice qué prenda es, qué talla y qué color.'),
 P('frecuencia', 'En tiendas se usan frecuencias de entre *ochocientos sesenta y novecientos sesenta megahercios*, y se pueden leer a varios metros.'),
 P('auburn', 'Un estudio de la Universidad de Auburn midió que, sin estos chips, el inventario de las tiendas acertaba de media un *sesenta y tres por ciento*.'),
 P('noventa_cinco', 'Con ellos, un *noventa y cinco*.'),
 P('quinientos', 'Inditex compró *quinientos millones* de chips solo para empezar.'),
 P('isla', 'Y su presidente de entonces lo resumió así: "cambia toda la operativa de la *tienda*".'),
 # 7 Alarma invisible
 P('alarma_dura', 'Durante años, el chip iba dentro de la *alarma de plástico*, que se quita en caja y se reutiliza.', cap='La alarma invisible'),
 P('alarma_invisible', 'En marzo de dos mil veinticinco, Zara empezó a probar en cuatro tiendas de España una alarma *invisible*:'),
 P('chip_blando', 'un chip blando dentro de la propia *prenda*.'),
 P('desactiva', 'Al cobrar, el dependiente lo *desactiva* con su móvil, y ya puedes salir sin *pitar*.'),
 # 8 Trucos
 P('musica', 'Con música lenta, compras más. Lo midieron en *mil novecientos ochenta y dos*.', cap='Los trucos de las tiendas de ropa'),
 P('super', 'Un estudio en un supermercado comparó música lenta y rápida:'),
 P('gasta_mas', 'con la lenta, la gente caminaba más despacio, pasaba más tiempo dentro y *gastaba más*.'),
 P('precios', 'Otro truco: los precios que acaban en noventa y cinco o noventa y nueve.'),
 P('primer_numero', 'Un estudio de dos mil cinco vio que nos fijamos en el *primer número*:'),
 P('diecinueve', 'diecinueve con noventa y cinco "parece" mucho menos que *veinte*.'),
 P('aterrizaje', 'Y la entrada: los primeros metros de una tienda son una *zona de aterrizaje*.'),
 P('acelerados', 'Al entrar aún vamos acelerados, así que lo importante se pone un poco más *adentro*.'),
 P('escasez', 'Zara añade su propio truco: la *escasez*.'),
 P('ahora_nunca', 'Pocas unidades y prendas que cambian cada semana te dicen: "si te gusta, es *ahora o nunca*".'),
 P('publicidad', '¿Y la publicidad? Zara apenas ha hecho anuncios en su historia:'),
 P('mejores_calles', 'su anuncio son sus tiendas, en las mejores calles de cada *ciudad*.'),
 # 9 Cierre
 P('coruna', 'Todo empezó en una sola tienda de *A Coruña*, en mil novecientos setenta y cinco.', cap='Cómo empezó todo'),
 P('cuarenta_mil', 'Hoy Inditex vende casi *cuarenta mil millones de euros* al año.'),
 P('secreto', 'Y gran parte del secreto no está en la ropa, sino en lo que *no ves*:'),
 P('resumen', 'camiones dos veces por semana, poca ropa de cada modelo… y un chip que se cuenta *solo*.'),
 P('pregunta', '¿Qué otra tienda o empresa quieres que expliquemos por dentro? Déjalo en los *comentarios*.'),
 P('suscribe', 'Si te ha gustado, *suscríbete*. Es gratis y nos ayuda *muchísimo*.'),
]

CTA = P('cta', 'Vídeo completo en el *canal*.')

def _por(*claves):
    m = {p['e']: p for p in PLANOS}
    return [m[k] if isinstance(k, str) else k for k in claves]

# 3 Shorts (analisis/reglas-3-shorts.md): gancho ≤10 palabras con cifra; coletilla SIEMPRE al final (Tono 4-dic).
SHORTS = {
 's1': dict(titulo='Zara recibe ropa nueva dos veces por semana', planos=_por(
     P('dos_semana', 'Zara recibe ropa nueva *dos veces por semana*.'),
     'dos_temporadas', 'pv_oi', 'de_golpe', 'poco_a_poco', 'cuatro_madrid', 'tres_semanas', 'cerca', 'poca', 'repone',
     'ya_vendre', 'ya_no_esta',
     CTA,
     P('ya_vendre', '¿Tú también has vuelto a por algo y ya no *estaba*?'))),
 's2': dict(titulo='Cuarenta personas, cinco horas: así se contaba un Zara', planos=_por(
     P('cuarenta', '*Cuarenta personas*, *cinco horas*: así se contaba un Zara.'),
     'wsj', 'seis_meses', 'r_diez', 'seis_semanas', 'r_chip_oculto', 'barras', 'r_sin_ver',
     'c_pila', 'c_ondas', 'c_contesta',
     CTA,
     P('c_numero', '¿Sabías que tu ropa lleva un *chip*?'))),
 's3': dict(titulo='Con música lenta compras más: lo midieron en 1982', planos=_por(
     'musica', 'super', 'gasta_mas', 'precios', 'primer_numero', 'diecinueve', 'aterrizaje', 'acelerados',
     'escasez', 'ahora_nunca',
     CTA,
     P('precios', '¿Cuál de estos trucos te ha pillado *alguna vez*?'))),
}
TITULO = 'Cómo funciona Zara por dentro: ropa nueva dos veces por semana'
