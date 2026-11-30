CATALOGS = {
    "districts": {"huancayo": "Huancayo", "tambo": "El Tambo", "chilca": "Chilca"},
    "categories": {
        "culture": "Cultura", "park": "Parques", "health": "Salud",
        "shop": "Comercio", "cafe": "Gastronomía", "service": "Servicios",
    },
    "facilities": {
        "ramp": "Rampa", "bathroom": "Baño adaptado",
        "tactile": "Piso táctil", "parking": "Estacionamiento accesible",
    },
    "report_types": {
        "blocked-ramp": "Rampa bloqueada", "bad-sidewalk": "Vereda dañada",
        "no-access": "Sin acceso", "incorrect-data": "Información incorrecta", "other": "Otro",
    },
    "report_statuses": {"pending": "Pendiente", "reviewing": "En revisión", "resolved": "Resuelto"},
    "travel_modes": {
        "walking": "A pie", "driving": "En auto", "bicycling": "Bicicleta", "transit": "Transporte público",
    },
}

DEMO_PLACES = [
    ("Plaza Constitución", "culture", "huancayo", "Jr. Puno y Calle Real",
     "El punto de encuentro de la ciudad. Descubre el centro histórico y planifica tu visita.",
     -12.0683, -75.2103, "plaza", ("ramp",)),
    ("Parque de la Identidad Wanka", "park", "huancayo", "Av. San Carlos",
     "Arte, piedra y tradición wanka en un espacio para recorrer con calma.",
     -12.0528, -75.1922, "park", ("ramp", "bathroom")),
    ("Cerrito de la Libertad", "park", "huancayo", "Av. Giráldez, zona alta",
     "Una mirada diferente al valle del Mantaro. Consulta las condiciones del acceso antes de salir.",
     -12.0709, -75.1920, "hill", ("parking",)),
    ("Real Plaza Huancayo", "shop", "huancayo", "Av. Ferrocarril",
     "Un punto de referencia para organizar compras y encuentros en el centro de la ciudad.",
     -12.0655, -75.2111, "shop", ("ramp", "bathroom", "parking")),
    ("Hospital Daniel Alcides Carrión", "health", "huancayo", "Av. Daniel Alcides Carrión",
     "Referencia de salud. Confirma directamente la entrada y servicios disponibles.",
     -12.0858, -75.2168, "health", ("ramp", "bathroom", "parking")),
    ("Plaza de Huamanmarca", "culture", "huancayo", "Calle Real y Jr. Loreto",
     "Un espacio cívico para conocer la historia y el movimiento de Huancayo.",
     -12.0717, -75.2095, "plaza", ("ramp",)),
    ("Parque de los Sombreros", "park", "tambo", "Zona urbana de El Tambo",
     "Un espacio inspirado en la identidad del valle. Consulta la ficha antes de visitarlo.",
     -12.0380, -75.2310, "park", ("ramp",)),
    ("Centro cultural del valle", "culture", "chilca", "Zona central de Chilca",
     "Lugar ficticio para demostrar búsqueda y consulta de espacios culturales.",
     -12.0910, -75.2010, "culture", ("ramp", "bathroom", "tactile")),
    ("Café del Mantaro", "cafe", "huancayo", "Centro de Huancayo",
     "Establecimiento ficticio para demostrar reseñas y criterios de accesibilidad.",
     -12.0661, -75.2070, "cafe", ("ramp", "bathroom")),
]

# Referencias públicas documentadas en docs/lugares.md. La ubicación es orientativa;
# ninguna ficha nueva acredita rampas, baños adaptados ni una entrada accesible.
PUBLIC_PLACES = [
    ("Catedral de Huancayo", "culture", "huancayo", "Lado este de la Plaza Constitución",
     "Templo de la Santísima Trinidad y patrimonio religioso del centro de Huancayo. "
     "Puedes combinar la visita con la Plaza Constitución. Ubicación de referencia; "
     "entrada y condiciones de accesibilidad pendientes de verificación en campo.",
     -12.067500, -75.209722, "culture"),
    ("Capilla de La Merced", "culture", "huancayo", "Calle Real, dos cuadras al norte de la Plaza Constitución",
     "Capilla histórica del centro de Huancayo, vinculada al Congreso Constituyente de 1839. "
     "Ubicación de referencia; consulta el ingreso y las condiciones de acceso antes de tu visita. "
     "No se han verificado facilidades de accesibilidad.",
     -12.066283, -75.211810, "culture"),
    ("Torre Torre", "park", "huancayo", "Sector Torre Torre, al este de Huancayo",
     "Formaciones de arcilla modeladas por la erosión, con paisaje natural y senderos de caminata. "
     "El marcador es una referencia del área, no una entrada accesible. "
     "Pendientes, superficie y continuidad del paso requieren evaluación en campo.",
     -12.060000, -75.181667, "hill"),
    ("Feria Dominical de Huancayo", "shop", "huancayo", "Av. Huancavelica, tramo de la feria dominical",
     "Feria tradicional con artesanía, textiles y productos regionales en la avenida Huancavelica. "
     "El marcador representa un punto de referencia de una feria que abarca varias cuadras. "
     "Confirma los cruces, el espacio de paso y la distribución de puestos al visitarla.",
     -12.070881, -75.214360, "shop"),
    ("Mercado Modelo de Huancayo", "shop", "huancayo", "Av. Ferrocarril 530, entre Jr. Huánuco y Jr. Cajamarca",
     "Mercado de abastos con secciones de alimentos, ropa y textiles, gestionado por su asociación de comerciantes. "
     "La ubicación es orientativa. Consulta qué ingreso y nivel permiten realizar tu compra; "
     "las facilidades de accesibilidad todavía no están verificadas.",
     -12.071938, -75.205414, "shop"),
    ("Universidad Nacional del Centro del Perú", "service", "tambo", "Av. Mariscal Castilla 3909, El Tambo",
     "Campus universitario de la UNCP en El Tambo, referencia para desplazamientos de estudio y trámites. "
     "Confirma la oficina, puerta autorizada y condiciones de ingreso antes de acudir. "
     "El marcador es orientativo y no acredita un acceso adaptado.",
     -12.033046, -75.237332, "culture"),
]
