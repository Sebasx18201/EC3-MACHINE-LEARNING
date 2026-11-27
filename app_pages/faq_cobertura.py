import re

from sklearn.feature_extraction.text import strip_accents_unicode


PALABRA = re.compile(r"\w+")
PALABRAS_DE_ENLACE = frozenset(
    "a al algun alguna como con cual cuales de del el en es la las lo los "
    "me mi mis o para por puede pueden puedo que quiera quiero quisiera "
    "se si son su sus te tu un una y".split()
)
CONTEXTO_DEL_GIMNASIO = frozenset("activefit gimnasio gym".split())

# Cada equivalencia representa un concepto, no una decisión de cobertura.
# Los detalles como cantidades, restricciones o entidades ajenas se conservan.
EQUIVALENCIAS = {
    "": "me gustaria|por favor|que hago|que ocurre|que pasa",
    "renovar": "renovacion|renovar|renuevo|renueva|renueve",
    "membresia": "abono|membresia|membresias|plan|planes|suscripcion|suscripciones",
    "periodicidad": "pago mensual|mensual|trimestral|semestral|anual",
    "fecha": "cuando|fecha",
    "vencer": "caduca|vencer|vence",
    "congelar": "congelar|congelo|pausar|pauso|suspender",
    "cancelar": "anular|anulo|cancelar|cancelo|dar de baja|doy de baja",
    "canal_digital": "en linea|por internet|online",
    "presencial": "de manera presencial|en persona|presencial",
    "familiar": "mi hija|mi hijo",
    "plan_persona_mayor": "adulto mayor|adulta mayor",
    "plan_estacional": "de verano|de invierno",
    "tramite": "asesor|asesora",
    "horario": "abre y cierra|abre|abren|cierra|cierran|hora|horario|horarios",
    "reservar": "apartar|aparto|reserva|reservar|reservo",
    "clase": "clase|clases|disciplina|disciplinas",
    "oferta": "disponible|disponibles|hay|ofrecen|tienen",
    "tipo": "tipo|tipos",
    "cambiar": "cambiar|cambio",
    "pagar": "pagar|pago",
    "cuota": "cuota|cuotas|mensualidad",
    "atraso": "atrasado|atraso|retraso",
    "invitar": "invitar|invito|llevar|llevo|traer|traigo",
    "amigo": "amiga|amigo",
    "prueba": "probar|prueba",
    "gratis": "gratis|gratuita|gratuito",
    "problema_de_acceso": (
        "no me dejan ingresar|no puedo ingresar|perdi el carnet|perdi mi carnet"
    ),
    "solicitar": "consigo|pedir|pido|solicitar|solicito",
    "entrenador_personal": "entrenador personal|entrenadores personales",
    "casillero": "casillero|casilleros",
    "guardar": "guardar cosas|guardar",
    "actualizar": "actualizar|actualizo",
    "personal": "personal|personales",
    "ver": "ve|ver",
    "presentar": "hago|presentar|presento",
    "reclamo": "queja|reclamo|sugerencia",
}
POR_EXPRESION = {
    expresion: concepto
    for concepto, expresiones in EQUIVALENCIAS.items()
    for expresion in expresiones.split("|")
}
EXPRESION = re.compile(
    r"\b(?:" + "|".join(
        re.escape(expresion)
        for expresion in sorted(POR_EXPRESION, key=len, reverse=True)
    ) + r")\b"
)
DURACION_DEL_PLAN = re.compile(
    r"\bde (?:\d+|un|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|doce) meses?\b"
)

# Cada fila define los conceptos necesarios y los detalles compatibles con
# esa FAQ. Una respuesta se toma siempre del CSV, nunca de este catálogo.
COBERTURA_POR_FAQ = {
    "¿Cómo renuevo mi membresía?": ("renovar membresia", "periodicidad"),
    "¿Cuándo vence mi membresía?": ("vencer membresia", "fecha"),
    "¿Puedo congelar mi membresía?": ("congelar membresia", "vacaciones"),
    "¿Cómo cancelo mi membresía?": (
        "cancelar",
        "membresia canal_digital presencial familiar plan_persona_mayor "
        "plan_estacional duracion_del_plan periodicidad hoy tarjeta tramite",
    ),
    "¿Cuáles son los horarios de atención?": ("horario", "atencion"),
    "¿A qué hora abre y cierra el gimnasio?": ("horario", "atencion"),
    "¿Cómo reservo una clase?": ("reservar clase", "canal_digital"),
    "¿Qué clases o disciplinas hay?": ("clase oferta", "tipo"),
    "¿Puedo cambiar de plan?": ("cambiar membresia", ""),
    "¿Cómo pago mi cuota?": ("pagar cuota", "donde"),
    "¿Qué pasa si me atraso en el pago?": ("atraso pagar", "cuota"),
    "¿Puedo traer a un amigo?": ("invitar amigo", ""),
    "¿Hay una clase de prueba gratuita?": ("clase prueba", "gratis oferta"),
    "¿Qué hago si perdí mi carnet o no puedo ingresar?": ("problema_de_acceso", ""),
    "¿Puedo pedir una constancia de mi membresía?": ("constancia membresia", "solicitar"),
    "¿Tienen entrenador personal?": ("entrenador_personal", "oferta"),
    "¿Hay casilleros?": ("casillero", "oferta guardar"),
    "¿Cómo actualizo mis datos?": ("actualizar datos", "donde personal"),
    "¿Quién ve mis datos personales?": ("quien ver datos", "personal"),
    "¿Cómo hago un reclamo o sugerencia?": ("reclamo", "donde presentar"),
}


def palabras_normalizadas(texto: str) -> str:
    return " ".join(PALABRA.findall(strip_accents_unicode(texto.lower())))


def faq_cubre_consulta(consulta: str, pregunta_faq: str) -> bool:
    normalizada = palabras_normalizadas(consulta)
    cobertura = COBERTURA_POR_FAQ.get(pregunta_faq)
    if cobertura is None:
        # Una nueva FAQ queda limitada a su consulta textual hasta definir su alcance.
        return normalizada == palabras_normalizadas(pregunta_faq)

    normalizada = DURACION_DEL_PLAN.sub(" duracion_del_plan ", normalizada)
    normalizada = EXPRESION.sub(lambda coincidencia: POR_EXPRESION[coincidencia[0]], normalizada)
    conceptos = set(normalizada.split()) - PALABRAS_DE_ENLACE - CONTEXTO_DEL_GIMNASIO
    necesarios, adicionales = cobertura
    conceptos_necesarios = set(necesarios.split())
    conceptos_admitidos = conceptos_necesarios.union(adicionales.split())
    return conceptos_necesarios <= conceptos <= conceptos_admitidos
