"""Modelos de ML para la gestión de trámites:
   1) prioridad (Alta/Media/Baja)  2) tiempo estimado de atención (días)  3) riesgo de error documental
"""
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
                             precision_score, r2_score, recall_score, roc_auc_score,
                             root_mean_squared_error)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from .config import DATA, MODELOS, REPORTES, SEMILLA

CAT = ["tipo_tramite", "area", "canal", "solicitante"]
NUM = ["n_docs_requeridos", "n_docs_faltantes", "mes", "dia_semana", "hora_ingreso",
       "carga_area", "dias_en_espera", "plazo_legal_dias", "critico", "monto_tasa"]
FEATURES = CAT + NUM
ORDEN_PRIORIDAD = ["Alta", "Media", "Baja"]


def _prep():
    return ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CAT)], remainder="passthrough")


def entrenar(verbose=True) -> dict:
    df = pd.read_csv(DATA / "tramites_historicos.csv")
    X = df[FEATURES]
    metricas = {}

    # ---- 1) prioridad
    y = df["prioridad"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEMILLA)
    clf = Pipeline([("prep", _prep()), ("m", RandomForestClassifier(
        n_estimators=300, min_samples_leaf=3, class_weight="balanced", random_state=SEMILLA, n_jobs=-1))])
    clf.fit(Xtr, ytr)
    pred = clf.predict(Xte)
    base = DummyClassifier(strategy="most_frequent").fit(Xtr, ytr)
    cv = cross_val_score(clf, X, y, cv=5, scoring="f1_macro", n_jobs=-1)
    metricas["prioridad"] = dict(
        accuracy=accuracy_score(yte, pred), f1_macro=f1_score(yte, pred, average="macro"),
        accuracy_baseline=accuracy_score(yte, base.predict(Xte)),
        f1_macro_cv5_media=cv.mean(), f1_macro_cv5_std=cv.std(),
        matriz_confusion=confusion_matrix(yte, pred, labels=ORDEN_PRIORIDAD).tolist(),
        recall_alta=recall_score(yte, pred, labels=["Alta"], average="macro"),
        precision_alta=precision_score(yte, pred, labels=["Alta"], average="macro"),
    )
    joblib.dump(clf, MODELOS / "prioridad.joblib")

    # ---- 2) tiempo de atención
    y = df["tiempo_atencion_dias"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=SEMILLA)
    reg = Pipeline([("prep", _prep()), ("m", GradientBoostingRegressor(
        n_estimators=300, max_depth=3, learning_rate=0.05, random_state=SEMILLA))])
    reg.fit(Xtr, ytr)
    pred = reg.predict(Xte)
    metricas["tiempo"] = dict(
        mae_dias=mean_absolute_error(yte, pred), rmse_dias=root_mean_squared_error(yte, pred),
        r2=r2_score(yte, pred), mae_baseline_media=mean_absolute_error(yte, np.full(len(yte), ytr.mean())))
    joblib.dump(reg, MODELOS / "tiempo.joblib")

    # ---- 3) error documental
    y = df["error_documental"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEMILLA)
    err = Pipeline([("prep", _prep()), ("m", RandomForestClassifier(
        n_estimators=300, min_samples_leaf=5, class_weight="balanced", random_state=SEMILLA, n_jobs=-1))])
    err.fit(Xtr, ytr)
    proba = err.predict_proba(Xte)[:, 1]
    pred = (proba >= 0.5).astype(int)
    metricas["error"] = dict(roc_auc=roc_auc_score(yte, proba), precision=precision_score(yte, pred),
                             recall=recall_score(yte, pred), f1=f1_score(yte, pred), tasa_error=float(y.mean()))
    joblib.dump(err, MODELOS / "error.joblib")

    # importancia de variables (modelo de prioridad)
    nombres = clf.named_steps["prep"].get_feature_names_out()
    imp = pd.Series(clf.named_steps["m"].feature_importances_, index=nombres).sort_values(ascending=False)
    imp.index = [i.replace("cat__", "").replace("remainder__", "") for i in imp.index]
    imp.to_csv(REPORTES / "importancia_variables_prioridad.csv", header=["importancia"])

    (REPORTES / "metricas_tramites.json").write_text(json.dumps(metricas, indent=2, ensure_ascii=False))
    if verbose:
        print(json.dumps(metricas, indent=2, ensure_ascii=False))
    return metricas


_cache = {}
def _modelo(nombre):
    if nombre not in _cache:
        _cache[nombre] = joblib.load(MODELOS / f"{nombre}.joblib")
    return _cache[nombre]


def predecir(registro: dict) -> dict:
    """Recibe un trámite (dict con las columnas FEATURES) y devuelve prioridad, días estimados y riesgo de error."""
    X = pd.DataFrame([registro])[FEATURES]
    clf = _modelo("prioridad")
    probas = dict(zip(clf.classes_, clf.predict_proba(X)[0]))
    return dict(
        prioridad=str(clf.predict(X)[0]),
        prob_alta=float(probas.get("Alta", 0.0)),
        dias_estimados=round(float(_modelo("tiempo").predict(X)[0]), 1),
        prob_error=float(_modelo("error").predict_proba(X)[0, 1]),
    )

if __name__ == "__main__":
    entrenar()
