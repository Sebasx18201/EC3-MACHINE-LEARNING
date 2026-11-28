import csv
from io import StringIO
from pathlib import Path
from urllib.parse import urlsplit

import requests
import streamlit as st


RUTA_FAQ = Path(__file__).resolve().parents[1] / "data" / "faq.csv"
DERIVACION = (
    "No encontré esa información en las preguntas frecuentes. "
    "Puedes consultar al personal del gimnasio para recibir ayuda."
)
INDISPONIBILIDAD = (
    "El chatbot no está disponible en este momento. "
    "Intenta de nuevo más tarde."
)


@st.cache_data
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

    return {
        f"faq-{indice:02d}": {"pregunta": fila["pregunta"], "respuesta": fila["respuesta"]}
        for indice, fila in enumerate(filas, start=1)
    }


def responder(pregunta, faq):
    try:
        url = st.secrets["N8N_FAQ_WEBHOOK_URL"].strip()
        clave = st.secrets["N8N_FAQ_WEBHOOK_KEY"].strip()
        origen = urlsplit(url)
        if (
            origen.scheme != "https"
            or not origen.hostname
            or origen.username is not None
            or origen.fragment
            or not clave
        ):
            return INDISPONIBILIDAD

        respuesta = requests.post(
            url,
            headers={"X-ActiveFit-Webhook-Key": clave},
            json={
                "consulta": pregunta,
                "faq": [{"id": id_faq, **entrada} for id_faq, entrada in faq.items()],
            },
            timeout=(3.05, 40),
            allow_redirects=False,
        )
        if respuesta.status_code != 200:
            return INDISPONIBILIDAD
        decision = respuesta.json()
    except (FileNotFoundError, KeyError, ValueError, AttributeError, requests.RequestException):
        return INDISPONIBILIDAD

    if decision == {"estado": "derivacion"}:
        return DERIVACION

    if (
        isinstance(decision, dict)
        and decision.keys() == {"estado", "faq_id"}
        and decision["estado"] == "respuesta"
        and isinstance(decision["faq_id"], str)
        and decision["faq_id"] in faq
    ):
        return faq[decision["faq_id"]]["respuesta"]

    return INDISPONIBILIDAD


st.title("Preguntas frecuentes")

try:
    faq = preparar_faq(RUTA_FAQ.read_bytes())
except (OSError, ValueError, csv.Error):
    st.error(INDISPONIBILIDAD)
    st.stop()

historial = st.session_state.setdefault("historial_faq", [])
for rol, mensaje in historial:
    st.chat_message(rol).text(mensaje)

pregunta = (st.chat_input("Escribe tu pregunta") or "").strip()
if pregunta:
    historial.append(("user", pregunta))
    st.chat_message("user").text(pregunta)
    with st.spinner("Buscando en las preguntas frecuentes…"):
        respuesta = responder(pregunta, faq)
    historial.append(("assistant", respuesta))
    st.chat_message("assistant").text(respuesta)
