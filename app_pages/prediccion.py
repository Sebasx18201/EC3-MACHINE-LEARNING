import json
from pathlib import Path
from pickle import UnpicklingError
from urllib.parse import urlsplit
from uuid import uuid4

import joblib
import pandas as pd
import requests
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


def guardar_prediccion(id_prediccion: str, nivel_alerta: str) -> None:
    url = st.secrets["SUPABASE_URL"].strip().rstrip("/")
    clave = st.secrets["SUPABASE_SECRET_KEY"].strip()
    origen = urlsplit(url)
    if (
        origen.scheme != "https"
        or not origen.hostname
        or origen.username is not None
        or origen.path
        or origen.query
        or origen.fragment
        or not clave.startswith("sb_secret_")
    ):
        raise ValueError("Configuración de Supabase inválida.")

    respuesta = requests.post(
        f"{url}/rest/v1/predicciones",
        headers={"apikey": clave, "Prefer": "return=minimal"},
        json={"id": id_prediccion, "nivel_alerta": nivel_alerta},
        timeout=(3.05, 5),
        allow_redirects=False,
    )
    if respuesta.status_code != 201:
        raise requests.RequestException("Supabase no confirmó la inserción.")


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
        nivel_alerta = "alto" if probabilidad_abandono >= umbral else "sin_alerta"
        if nivel_alerta == "alto":
            st.warning("Riesgo de abandono alto.")
        else:
            st.info("No se activa la alerta de abandono.")

        id_prediccion = str(uuid4())
        try:
            guardar_prediccion(id_prediccion, nivel_alerta)
        except (FileNotFoundError, KeyError, ValueError, AttributeError):
            st.info("Configura Streamlit Secrets para guardar las predicciones en Supabase.")
        except requests.RequestException:
            st.warning(f"No se pudo confirmar el guardado en Supabase. ID {id_prediccion}.")
        else:
            st.success(f"Predicción guardada en Supabase. ID {id_prediccion}.")
