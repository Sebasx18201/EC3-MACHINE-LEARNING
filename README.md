# ActiveFit

Aplicación de Machine Learning del proyecto ActiveFit. Incluye el inicio, el chatbot de Preguntas frecuentes y la predicción de riesgo de abandono.

## Ejecutar en VS Code

Abre esta carpeta en VS Code con Python 3.12 o posterior instalado y ejecuta estos comandos en la terminal PowerShell integrada.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
~~~

Abre la URL local que muestra Streamlit. El chatbot funciona sin credenciales.

## Probar el chatbot

Si ya tienes el entorno virtual, vuelve a ejecutar la instalación de `requirements.txt` para agregar scikit-learn. Entra a **Preguntas frecuentes** y escribe `¿Cómo renuevo mi membresía?`. Compara la respuesta con la fila correspondiente de `data/faq.csv`. Luego escribe `¿Cómo cancelo mi suscripción a Netflix?` o `¿Cuáles son los horarios de atención del banco?` y verifica que el chat ofrezca consultar al personal del gimnasio. Prueba `¿Cómo cancelo mi suscripción al gimnasio?` para comprobar que la reformulación sobre ActiveFit todavía devuelve la respuesta aprobada. Envía otra pregunta o cambia de página y vuelve para comprobar que los mensajes anteriores se conservan en la misma sesión de Streamlit.

El umbral se configura en `UMBRAL_CHAT` en `app_pages/preguntas_frecuentes.py`. Su valor inicial es `0.30`, pendiente de evaluación. El chat compara la consulta con las preguntas del CSV mediante TF-IDF de palabras y pares de palabras, sin distinguir mayúsculas ni tildes. Selecciona la FAQ con mayor similitud del coseno y devuelve su texto guardado si alcanza el umbral y pasa la comprobación de cobertura. En un empate selecciona la primera coincidencia por orden del CSV.

La comprobación de cobertura se configura en `app_pages/faq_cobertura.py`. Examina la consulta completa, reconoce sinónimos y comprueba que estén los conceptos necesarios de la FAQ candidata y que todos los detalles restantes sean compatibles con ella. Si falta un concepto o aparece un detalle sin cubrir, ofrece consultar al personal del gimnasio. Cuando se agregue una pregunta al CSV, se debe definir su cobertura para que acepte reformulaciones.

## Archivos

- `streamlit_app.py` configura el inicio y la navegación.
- `app_pages/` contiene la página de Predicción y el chatbot de Preguntas frecuentes.
- `data/faq.csv` contiene la fuente aprobada de preguntas y respuestas.
- `referencia/2_Preguntas_frecuentes.py` conserva el prototipo con TF-IDF de la compañera para consulta.
- `requirements.txt` declara las dependencias de la aplicación.
- `.gitignore` excluye el entorno virtual, los secretos locales, los archivos temporales, el dataset y el informe interno de pruebas.


## Predicción de abandono

La página carga el pipeline de `models/modelo_final.joblib` y el umbral de `models/config_modelo.json`. Ambos archivos deben acompañar a la app. El pipeline recibe las columnas en este orden.

| Columna | Tipo en el CSV | Dato |
| --- | --- | --- |
| `Age` | Entero | Edad en años |
| `EnrollmentDuration` | Entero | Duración de la inscripción en meses |
| `LifetimeValue` | Decimal | Importe total pagado durante la inscripción, en euros |
| `AverageFrequency` | Decimal | Frecuencia media de visitas por semana |
| `RealNumberOfVisits` | Entero | Visitas reales en los últimos dos meses de la inscripción |
| `NumberOfActivities` | Entero | Número de actividades |
| `NumberOfRenewals` | Entero | Número de renovaciones |
| `Gender` | Texto | `Female` o `Male` |

`Dropout=1` corresponde a abandono y `Dropout=0` a permanencia. La alerta se activa cuando la probabilidad de la clase 1 es mayor o igual al umbral de `0.66`. La página muestra solo el resultado de la alerta.

`entrenar_modelo_final.py` contiene la segunda celda de `Machin_F2_5.ipynb`. Para reproducir la exportación, ejecuta desde `models/` el comando siguiente con la ruta local del CSV. El script escribe ambos artefactos en el directorio desde el que se ejecuta.

~~~powershell
..\.venv\Scripts\python.exe ..\entrenar_modelo_final.py 'C:\Users\SEBAS\Downloads\DadosV3.csv'
~~~

El script lee el CSV con `sep=";"`. El CSV queda fuera de Git y la app funciona con los dos artefactos exportados. [Descripción original del dataset](https://doi.org/10.1016/j.dib.2021.107054)

## Integraciones pendientes

- **Supabase.** Definir qué información se guardará, para qué se usará y qué roles podrán acceder a ella. Mantener activas las políticas de seguridad y comenzar a guardar información solo después de acordar los datos y las reglas de acceso.
- **Credenciales.** Cuando se habiliten las integraciones, leer las claves desde `st.secrets` o variables de entorno. Mantener las credenciales fuera de Git.

Cuando se integren los servicios externos, `integrations/` puede alojar el código de conexión.


## Publicación y mediciones F6B

### Publicar una sola app

1. Incorpora la versión que quieres publicar a la rama de despliegue del [repositorio EC3-MACHINE-LEARNING](https://github.com/Sebasx18201/EC3-MACHINE-LEARNING). Incluye `requirements.txt`, `data/faq.csv`, `models/modelo_final.joblib` y `models/config_modelo.json` junto con el código de la app.
2. En [Streamlit Community Cloud](https://share.streamlit.io/), conecta GitHub y crea una sola app. Selecciona el repositorio `Sebasx18201/EC3-MACHINE-LEARNING`, la rama que contiene la versión a desplegar y `streamlit_app.py` como archivo de entrada. Ese archivo reúne Inicio, Predicción y Preguntas frecuentes en la misma app. [Guía de despliegue](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
3. Verifica que las tres páginas abran y prueba una predicción, una respuesta aprobada y una derivación del chatbot. Registra la URL publicada y el commit desplegado. Cuando se integre Supabase, configura las credenciales que correspondan en **Secrets** de Community Cloud. [Guía de secretos](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

**Estado de publicación** — La integración del modelo está disponible en local. El despliegue de esta versión y la integración de Supabase siguen pendientes.

### Registro de resultados

| Indicador | Unidad | Estado |
| --- | --- | --- |
| Mediana del tiempo de predicción | ms | Pendiente de medición local |
| Percentil 95 del tiempo de predicción | ms | Pendiente de medición local |
| Mediana del tiempo de respuesta de la app publicada | ms | Pendiente del despliegue |
| Tamaño de `modelo_final.joblib` | bytes | 47 605 970 |
| Preguntas de prueba del chatbot | cantidad | Pendiente de la evaluación |
| Respuestas correctas | % del total | Pendiente de la evaluación |
| Derivaciones correctas | % del total | Pendiente de la evaluación |
| Derivaciones innecesarias | % del total | Pendiente de la evaluación |
| Respuestas incorrectas | % del total | Pendiente de la evaluación |
| Regla o umbral para responder o derivar | configuración aplicada | `0.30` inicial y comprobación de cobertura de la FAQ candidata. Evaluación final pendiente. |

**Tiempo de predicción.** Carga el `.joblib` una vez y ejecuta llamadas de calentamiento antes de medir. Con casos representativos que respeten el esquema real, cronometra cada llamada de un registro con `time.perf_counter()`, desde la entrada al preprocesamiento hasta que se obtiene la salida del modelo. Si el preprocesamiento está dentro del pipeline, basta con cronometrar la llamada al pipeline. Registra cada duración en milisegundos mediante `(fin - inicio) * 1000`. Calcula la mediana con `statistics.median(tiempos_ms)` y el p95 con `numpy.percentile(tiempos_ms, 95, method="linear")`. Guarda el número de llamadas medidas y las condiciones de ejecución. La carga inicial, la red y el renderizado quedan fuera del cronómetro.

**Respuesta de la app publicada.** Usa como operación de referencia el envío de una predicción. En un navegador, cronometra desde el clic en el botón de envío hasta que se vea el resultado de ese envío. Repite en la URL publicada con un conjunto fijo de casos y calcula la mediana de las duraciones en milisegundos de los intentos completados. Registra el navegador, las condiciones de red y cuántos intentos finalizaron o fallaron. Si mides el primer arranque tras un periodo de inactividad, regístralo por separado de las interacciones con la app activa.

**Tamaño del modelo.** En PowerShell, ejecuta `(Get-Item -LiteralPath '.\models\modelo_final.joblib').Length`, ajustando la ruta al archivo realmente desplegado. Registra el tamaño en bytes y la versión o SHA-256 del artefacto.

**Evaluación del chatbot.** Antes de probar, prepara y etiqueta preguntas textuales, reformulaciones, preguntas fuera de cobertura que compartan palabras con las FAQ y casos ambiguos. Para cada caso, indica la respuesta aprobada esperada de `data/faq.csv` o la derivación esperada. Usa un grupo de preguntas para comparar umbrales, empezando por `0.30`, y reserva otro para evaluar el umbral elegido. Registra por caso el ID, la pregunta, el resultado esperado, la salida observada, el umbral aplicado y una de estas categorías.

| Categoría | Criterio |
| --- | --- |
| Respuesta correcta | Devuelve la respuesta aprobada que corresponde a la pregunta. |
| Derivación correcta | Ante una consulta etiquetada para derivación, indica que no encontró la información y ofrece consultar al personal del gimnasio. |
| Derivación innecesaria | Deriva una pregunta para la que existe una respuesta aprobada aplicable. |
| Respuesta incorrecta | Da contenido erróneo, ajeno o inventado, o falla sin responder ni derivar. |

Por cada categoría registra su conteo y calcula `100 * conteo / total de preguntas evaluadas`. Las cuatro categorías son excluyentes y sus conteos deben sumar el total. Registra la versión de la FAQ, el umbral final y la regla de cobertura aplicada. Incluye consultas con detalles ajenos, con un dato específico ausente de la FAQ o con varias solicitudes en una misma pregunta, además de reformulaciones válidas con vocabulario parecido. Tras elegir el valor con el grupo de ajuste, actualiza `UMBRAL_CHAT` y completa la tabla con los resultados del grupo reservado para la evaluación final.

Para cada medición, conserva la fecha, el entorno, el commit, la versión del modelo o del chatbot y el registro de pruebas que permita reproducir el cálculo.
