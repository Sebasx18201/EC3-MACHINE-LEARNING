import csv
from io import StringIO
from pathlib import Path

import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app_pages.faq_cobertura import faq_cubre_consulta


RUTA_FAQ = Path(__file__).resolve().parents[1] / "data" / "faq.csv"
UMBRAL_CHAT = 0.30  # Valor inicial, pendiente de evaluación para F6B.
DERIVACION = (
    "No encontré esa información en las preguntas frecuentes. "
    "Puedes consultar al personal del gimnasio para recibir ayuda."
)


@st.cache_resource
def preparar_faq(contenido_csv: bytes):
    with StringIO(contenido_csv.decode("utf-8-sig"), newline="") as archivo:
        lector = csv.DictReader(archivo, strict=True)
        if not {"pregunta", "respuesta"}.issubset(lector.fieldnames or []):
            raise ValueError("El CSV debe incluir las columnas pregunta y respuesta.")
        filas = list(lector)

    if not filas or any(
        not (fila["pregunta"] or "").strip() or not (fila["respuesta"] or "").strip()
        for fila in filas
    ):
        raise ValueError("Cada FAQ debe tener una pregunta y una respuesta.")

    preguntas = tuple(fila["pregunta"] for fila in filas)
    respuestas = tuple(fila["respuesta"] for fila in filas)
    vectorizador = TfidfVectorizer(strip_accents="unicode", ngram_range=(1, 2))
    matriz_faq = vectorizador.fit_transform(preguntas)
    return preguntas, respuestas, vectorizador, matriz_faq


st.title("Preguntas frecuentes")

try:
    preguntas, respuestas, vectorizador, matriz_faq = preparar_faq(RUTA_FAQ.read_bytes())
except (OSError, ValueError, csv.Error):
    st.error("Las preguntas frecuentes no están disponibles en este momento.")
    st.info("Puedes consultar al personal del gimnasio para recibir ayuda.")
    st.stop()

historial = st.session_state.setdefault("historial_faq", [])
pregunta = (st.chat_input("Escribe tu pregunta") or "").strip()

if pregunta:
    vector_pregunta = vectorizador.transform([pregunta])
    similitudes = cosine_similarity(vector_pregunta, matriz_faq).ravel()
    mejor_indice = similitudes.argmax()
    respuesta = DERIVACION
    if similitudes[mejor_indice] >= UMBRAL_CHAT and faq_cubre_consulta(
        pregunta, preguntas[mejor_indice]
    ):
        respuesta = respuestas[mejor_indice]

    historial.extend([("user", pregunta), ("assistant", respuesta)])

for rol, mensaje in historial:
    st.chat_message(rol).text(mensaje)
