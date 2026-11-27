import streamlit as st


def inicio():
    st.title("ActiveFit")
    st.write(
        "El proyecto integrará la predicción del riesgo de abandono "
        "y un chatbot de preguntas frecuentes para socios."
    )


st.set_page_config(page_title="ActiveFit", page_icon=":material/fitness_center:")

pagina = st.navigation(
    [
        st.Page(inicio, title="Inicio", icon=":material/home:", default=True),
        st.Page(
            "app_pages/prediccion.py",
            title="Predicción",
            icon=":material/analytics:",
        ),
        st.Page(
            "app_pages/preguntas_frecuentes.py",
            title="Preguntas frecuentes",
            icon=":material/forum:",
        ),
    ]
)
pagina.run()
