import streamlit as st


def inicio():
    st.title("ActiveFit")
    st.write(
        "ActiveFit permite evaluar el riesgo de abandono "
        "y consultar preguntas frecuentes de los socios."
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
