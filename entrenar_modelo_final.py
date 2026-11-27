"""ActivaFit · Modelo final (ganador del benchmarking: Random Forest)

Entrena el Random Forest con las 8 variables del informe, fija el umbral operativo
y guarda el modelo en modelo_final.joblib y los metadatos en config_modelo.json.

Uso:  python entrenar_modelo_final.py DadosV3.csv
"""
import json
import sys

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (balanced_accuracy_score, confusion_matrix,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import (StratifiedKFold, cross_val_predict,
                                     train_test_split)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Nombre del CSV: se toma de la línea de comandos si se pasa un .csv; en Colab/Jupyter
# (donde sys.argv trae argumentos internos como "-f") se usa el nombre por defecto.
CSV = next((a for a in sys.argv[1:] if a.endswith(".csv")), "DadosV3.csv")
SEED = 42
RECALL_META = 0.90

NUM = ["Age", "EnrollmentDuration", "LifetimeValue", "AverageFrequency",
       "RealNumberOfVisits", "NumberOfActivities", "NumberOfRenewals"]
CAT = ["Gender"]

# 1. Datos y partición (la misma del informe: 80/20 estratificada, random_state=42)
df = pd.read_csv(CSV, sep=";")
y = df["Dropout"].astype(int)
X = df[NUM + CAT]
X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=SEED)

# 2. Pipeline: el preprocesamiento va dentro, así no hay fuga de datos
pipe = Pipeline([
    ("pre", ColumnTransformer([
        ("num", StandardScaler(), NUM),
        ("cat", OneHotEncoder(drop="first"), CAT),
    ])),
    ("clf", RandomForestClassifier(n_estimators=200, random_state=SEED, n_jobs=-1)),
])

# 3. Umbral: el más alto con recall >= 90 % en predicciones fuera de pliegue (solo entrenamiento)
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
oof = cross_val_predict(pipe, X_tr, y_tr, cv=cv, method="predict_proba")[:, 1]
umbral = max(t for t in np.linspace(0.05, 0.95, 91)
             if recall_score(y_tr, oof >= t) >= RECALL_META)

# 4. Ajuste final con el conjunto de entrenamiento y evaluación única en el examen
pipe.fit(X_tr, y_tr)
prob = pipe.predict_proba(X_te)[:, 1]
pred = (prob >= umbral).astype(int)
tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
metricas = {
    "recall": round(recall_score(y_te, pred), 3),
    "precision": round(precision_score(y_te, pred), 3),
    "balanced_accuracy": round(balanced_accuracy_score(y_te, pred), 3),
    "auc_roc": round(roc_auc_score(y_te, prob), 3),
    "alertados_pct": float(round(pred.mean() * 100, 1)),
    "FN": int(fn), "FP": int(fp),
}
print("Umbral:", round(float(umbral), 2))
print("Examen:", metricas)

# 5. Guardado
joblib.dump(pipe, "modelo_final.joblib")
with open("config_modelo.json", "w", encoding="utf-8") as f:
    json.dump({
        "modelo": "RandomForestClassifier(n_estimators=200, random_state=42)",
        "variables": NUM + CAT,
        "umbral": round(float(umbral), 2),
        "regla": "predict_proba[:, 1] >= umbral  ->  riesgo de abandono alto",
        "metricas_examen": metricas,
        "sklearn": sklearn.__version__,
    }, f, indent=2, ensure_ascii=False)
print("Guardados: modelo_final.joblib y config_modelo.json")

# 6. Ejemplo de uso (así lo carga la plataforma web)
# m = joblib.load("modelo_final.joblib")
# riesgo = m.predict_proba(socios[NUM + CAT])[:, 1]
# alerta = riesgo >= 0.66