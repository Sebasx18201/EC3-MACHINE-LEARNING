import json
from pathlib import Path
from pickle import UnpicklingError

import joblib
import pandas as pd
import sklearn
import streamlit as st


RUTA_MODELOS = Path(__file__).resolve().parents[1] / "models"
CAMPOS_NUMERICOS = (
    ("Age", "Edad (años)", 0, 1),
    ("EnrollmentDuration", "Duración de la inscripción (meses)", 0, 1),
    ("LifetimeValue", "Importe total pagado durante la inscripción (€)", 0.0, 0.01),
    ("AverageFrequency", "Frecuencia media semanal de visitas", 0.0, 0.01),
    ("RealNumberOfVisits", "Visitas en los últimos dos meses de inscripción", 0, 1),
    ("NumberOfActivities", "Número de actividades", 1, 1),
    ("NumberOfRenewals", "Número de renovaciones", 0, 1),
)
VARIABLES = [nombre for nombre, _, _, _ in CAMPOS_NUMERICOS] + ["Gender"]


@st.cache_resource
def cargar_modelo():
    with (RUTA_MODELOS / "config_modelo.json").open(encoding="utf-8") as archivo:
        config = json.load(archivo)

    if config["sklearn"] != sklearn.__version__:
        raise ValueError("La versión de scikit-learn no coincide con la del modelo.")

    umbral = config["umbral"]
    if config["variables"] != VARIABLES or not 0 <= umbral <= 1:
        raise ValueError("La configuración del modelo no coincide con el formulario.")

    modelo = joblib.load(RUTA_MODELOS / "modelo_final.joblib")
    generos = tuple(modelo.named_steps["pre"].named_transformers_["cat"].categories_[0])
    if (
        list(modelo.feature_names_in_) != VARIABLES
        or list(modelo.classes_) != [0, 1]
        or generos != ("Female", "Male")
    ):
        raise ValueError("Las entradas o clases del modelo no coinciden con las verificadas.")

    return modelo, umbral, generos


st.title("Predicción")

try:
    modelo, umbral, generos = cargar_modelo()
except (OSError, EOFError, UnpicklingError, AttributeError, ValueError, KeyError, TypeError):
    st.error("La predicción no está disponible. Revisa los archivos y las dependencias del modelo.")
    st.stop()

with st.form("prediccion_abandono"):
    datos = {
        nombre: st.number_input(etiqueta, min_value=minimo, value=None, step=paso, key=nombre)
        for nombre, etiqueta, minimo, paso in CAMPOS_NUMERICOS
    }
    datos["Gender"] = st.selectbox(
        "Género",
        generos,
        index=None,
        format_func={"Female": "Femenino", "Male": "Masculino"}.__getitem__,
        key="Gender",
    )
    enviado = st.form_submit_button("Evaluar riesgo de abandono")

if enviado:
    if any(valor is None for valor in datos.values()):
        st.error("Completa los ocho campos para evaluar el riesgo.")
    else:
        entrada = pd.DataFrame([datos], columns=VARIABLES)
        probabilidad_abandono = modelo.predict_proba(entrada)[0, 1]
        if probabilidad_abandono >= umbral:
            st.warning("Riesgo de abandono alto.")
        else:
            st.info("No se activa la alerta de abandono.")
