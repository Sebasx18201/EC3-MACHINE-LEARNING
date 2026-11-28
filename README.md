# ActiveFit

Aplicación de Machine Learning del proyecto ActiveFit. Incluye el inicio, el chatbot de Preguntas frecuentes y la predicción de riesgo de abandono.

## Ejecutar en VS Code

Abre esta carpeta en VS Code con Python 3.12 o posterior instalado y ejecuta estos comandos en la terminal PowerShell integrada.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
~~~

Abre la URL local que muestra Streamlit. Para usar el chatbot, configura el webhook de n8n según la sección siguiente.

## Instalar y probar el chatbot de n8n

Streamlit lee `data/faq.csv` y asigna un ID a cada fila según su posición (`faq-01`, `faq-02`, etc.). En cada POST envía la consulta actual y las 20 entradas con `id`, `pregunta` y `respuesta`. Al editar el CSV, el cambio llega al flujo con la siguiente solicitud. El historial queda en la sesión de Streamlit. Escribe consultas de prueba sin datos personales.

En n8n, Gemini clasifica si una sola entrada cubre toda la consulta. El webhook devuelve `{"estado":"respuesta","faq_id":"faq-03"}` o `{"estado":"derivacion"}`. El workflow valida el ID y Streamlit lo vuelve a comprobar contra las entradas enviadas en esa solicitud. Streamlit toma el texto que muestra del CSV. Ante una falla de conexión, credenciales o respuesta inválida, muestra un aviso de indisponibilidad.

1. En n8n Cloud, crea un workflow y elige **⋯ → Import from File**. Importa [n8n/activefit_faq.json](n8n/activefit_faq.json). [Guía para importar workflows](https://docs.n8n.io/workflows/export-import/)
2. En **Webhook ActivaFit**, asigna una credencial **Header Auth**. En **Name** escribe `X-ActiveFit-Webhook-Key` y en **Value** guarda un secreto largo generado para esta conexión.
3. En **Clasificar con Gemini**, asigna otra credencial **Header Auth**. En **Name** escribe `x-goog-api-key` y en **Value** pega tu clave de Gemini. La clave permanece en n8n. El nodo usa `gemini-3.1-flash-lite`. [Modelo de Gemini](https://aistudio.google.com/docs/models/gemini-3.1-flash-lite)
4. Guarda y publica el workflow. Copia la **Production URL** del nodo **Webhook ActivaFit**. [URLs del webhook](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.webhook/)
5. Agrega estos valores a **Streamlit Community Cloud → App settings → Secrets** para el despliegue de esta versión. Para una prueba local, puedes usar `.streamlit/secrets.toml`. Conserva las otras entradas de Secrets de la app.

~~~toml
N8N_FAQ_WEBHOOK_URL = "<Production URL del webhook>"
N8N_FAQ_WEBHOOK_KEY = "<secreto de Header Auth del webhook>"
~~~

En **Preguntas frecuentes**, prueba estas consultas:

| Consulta | Resultado esperado |
| --- | --- |
| ¿Puedo congelar mi membresía? | «Sí. Solicite el congelamiento en recepción indicando el motivo y el tiempo.» |
| ¿Puedo dejar mi plan en pausa? | La misma respuesta aprobada. |
| ¿Cuánto cuesta congelarla? | Derivación al personal. El FAQ no indica el precio. |

Las pruebas son casos de aceptación del flujo. Registra por separado los resultados que observes cuando pruebes la versión publicada.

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

## Registrar predicciones en Supabase

Cuando envías un formulario completo, la app calcula el resultado y registra una fila con un ID generado para esa predicción y su nivel de alerta. Supabase asigna la fecha. Los valores posibles del nivel son `alto` y `sin_alerta`. La app envía únicamente `id` y `nivel_alerta`. Los campos del formulario, la probabilidad y los datos de contacto quedan fuera.

1. En **SQL Editor** de tu proyecto de Supabase, abre y ejecuta el contenido de [supabase/predicciones.sql](supabase/predicciones.sql) una vez para crear `public.predicciones`. La tabla activa RLS, restringe el acceso de `anon` y `authenticated` y concede `INSERT` a `service_role`. La clave secreta usa `service_role` desde el servidor de Streamlit y ese rol omite RLS. [Claves de Supabase](https://supabase.com/docs/guides/getting-started/api-keys)
2. Copia la **Project URL** desde **Connect** y una **Secret key** desde **Settings → API Keys** de ese mismo proyecto. En Streamlit Community Cloud, abre **App settings → Secrets**. Para ejecución local, usa `.streamlit/secrets.toml`, excluido de Git. Guarda estos dos valores en formato TOML y reemplaza los marcadores con los valores de tu proyecto. [Secretos en Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

~~~toml
SUPABASE_URL = "https://<referencia-del-proyecto>.supabase.co"
SUPABASE_SECRET_KEY = "<clave secreta del proyecto que empieza por sb_secret_>"
~~~

3. Abre **Predicción**, completa el formulario con datos de prueba y pulsa **Evaluar riesgo de abandono**. Cuando Supabase confirma la inserción, la app muestra **Predicción guardada en Supabase** y el ID del registro.
4. En Supabase, abre **Table Editor → public → predicciones** y busca ese ID. Comprueba que `creado_en` corresponde a la prueba y que `nivel_alerta` es `alto` si la app mostró riesgo alto o `sin_alerta` si no activó la alerta.

Si la app avisa que faltan los secretos, puede seguir calculando la predicción. Si informa que no pudo confirmar el guardado, puedes buscar el ID que muestra antes de volver a enviar el formulario.


## Publicación y mediciones F6B

### Publicar una sola app

1. Incorpora la versión que quieres publicar a la rama de despliegue del [repositorio EC3-MACHINE-LEARNING](https://github.com/Sebasx18201/EC3-MACHINE-LEARNING). Incluye `requirements.txt`, `data/faq.csv`, `models/modelo_final.joblib` y `models/config_modelo.json` junto con el código de la app.
2. En [Streamlit Community Cloud](https://share.streamlit.io/), conecta GitHub y crea una sola app. Selecciona el repositorio `Sebasx18201/EC3-MACHINE-LEARNING`, la rama que contiene la versión a desplegar y `streamlit_app.py` como archivo de entrada. Ese archivo reúne Inicio, Predicción y Preguntas frecuentes en la misma app. [Guía de despliegue](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
3. Verifica que las tres páginas abran y prueba una predicción, una respuesta aprobada y una derivación del chatbot. Registra la URL publicada y el commit desplegado. Para activar el registro de predicciones, crea la tabla en Supabase y configura sus valores en **Secrets** de Community Cloud. [Guía de secretos](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management)

**Estado de publicación** — El código de registro está disponible en local. Para habilitarlo en la app publicada, despliega el cambio, crea la tabla y configura los secretos.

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
| Regla para responder o derivar | configuración aplicada | Gemini verifica la cobertura completa de una entrada y el flujo valida su ID. Evaluación final pendiente. |

**Tiempo de predicción.** Carga el `.joblib` una vez y ejecuta llamadas de calentamiento antes de medir. Con casos representativos que respeten el esquema real, cronometra cada llamada de un registro con `time.perf_counter()`, desde la entrada al preprocesamiento hasta que se obtiene la salida del modelo. Si el preprocesamiento está dentro del pipeline, basta con cronometrar la llamada al pipeline. Registra cada duración en milisegundos mediante `(fin - inicio) * 1000`. Calcula la mediana con `statistics.median(tiempos_ms)` y el p95 con `numpy.percentile(tiempos_ms, 95, method="linear")`. Guarda el número de llamadas medidas y las condiciones de ejecución. La carga inicial, la red y el renderizado quedan fuera del cronómetro.

**Respuesta de la app publicada.** Usa como operación de referencia el envío de una predicción. En un navegador, cronometra desde el clic en el botón de envío hasta que se vea el resultado de ese envío. Repite en la URL publicada con un conjunto fijo de casos y calcula la mediana de las duraciones en milisegundos de los intentos completados. Registra el navegador, las condiciones de red y cuántos intentos finalizaron o fallaron. Si mides el primer arranque tras un periodo de inactividad, regístralo por separado de las interacciones con la app activa.

**Tamaño del modelo.** En PowerShell, ejecuta `(Get-Item -LiteralPath '.\models\modelo_final.joblib').Length`, ajustando la ruta al archivo realmente desplegado. Registra el tamaño en bytes y la versión o SHA-256 del artefacto.

**Evaluación del chatbot.** Antes de probar, prepara y etiqueta preguntas textuales, reformulaciones, preguntas fuera de cobertura que compartan palabras con las FAQ y casos ambiguos. Para cada caso, indica la respuesta aprobada esperada de `data/faq.csv` o la derivación esperada. Reserva un grupo de preguntas nuevas para evaluar la versión final. Registra por caso el ID, la pregunta, el resultado esperado, la salida observada y una de estas categorías.

| Categoría | Criterio |
| --- | --- |
| Respuesta correcta | Devuelve la respuesta aprobada que corresponde a la pregunta. |
| Derivación correcta | Ante una consulta etiquetada para derivación, indica que no encontró la información y ofrece consultar al personal del gimnasio. |
| Derivación innecesaria | Deriva una pregunta para la que existe una respuesta aprobada aplicable. |
| Respuesta incorrecta | Da contenido erróneo, ajeno o inventado, o falla sin responder ni derivar. |

Por cada categoría registra su conteo y calcula `100 * conteo / total de preguntas evaluadas`. Las cuatro categorías son excluyentes y sus conteos deben sumar el total. Registra la versión de la FAQ, la versión del workflow, el modelo Gemini y la regla de cobertura. Incluye consultas con detalles ajenos, con un dato específico ausente de la FAQ o con varias solicitudes en una misma pregunta, además de reformulaciones válidas con vocabulario parecido. Completa la tabla con los resultados del grupo reservado para la evaluación final e identifica la versión evaluada en cada prueba.

Para cada medición, conserva la fecha, el entorno, el commit, la versión del modelo o del chatbot y el registro de pruebas que permita reproducir el cálculo.
