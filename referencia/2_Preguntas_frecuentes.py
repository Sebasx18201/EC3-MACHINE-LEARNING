import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

UMBRAL_CHAT = 0.30   # usar el umbral calibrado en Colab
DERIVA = "No tengo esa información. Le derivo con una persona del equipo del gimnasio."

@st.cache_resource
def preparar():
    faq = pd.read_csv("faq.csv")
    vec = TfidfVectorizer(strip_accents="unicode", lowercase=True, ngram_range=(1, 2))
    matriz = vec.fit_transform(faq["pregunta"])
    return faq, vec, matriz

faq, vec, matriz = preparar()

def responder(texto):
    sim = cosine_similarity(vec.transform([texto]), matriz)[0]
    i = sim.argmax()
    if sim[i] < UMBRAL_CHAT:
        return DERIVA
    return faq.loc[i, "respuesta"]

st.subheader("Preguntas frecuentes")
if "historial" not in st.session_state:
    st.session_state.historial = []
for rol, texto in st.session_state.historial:
    st.chat_message(rol).write(texto)
pregunta = st.chat_input("Escriba su pregunta")
if pregunta:
    respuesta = responder(pregunta)
    st.session_state.historial += [("user", pregunta), ("assistant", respuesta)]
    st.chat_message("user").write(pregunta)
    st.chat_message("assistant").write(respuesta)
