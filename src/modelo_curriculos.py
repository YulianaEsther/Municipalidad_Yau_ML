"""Selección de currículos: anonimización + similitud TF-IDF con el perfil del puesto + clasificador supervisado.

El modelo NUNCA usa género, edad, nombre, DNI ni contacto (se eliminan antes de procesar) para reducir sesgos
y cumplir la Ley N.° 29733 de Protección de Datos Personales. La decisión final siempre es humana.
"""
import json
import re
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import train_test_split

from .config import DATA, MODELOS, REPORTES, SEMILLA
from .generar_datos import PUESTOS

COLS = ["similitud", "anios_experiencia", "nivel_formacion", "n_certificaciones", "cumple_exp_min", "cumple_formacion_min"]


def anonimizar_texto(t: str) -> str:
    t = re.sub(r"[\w\.-]+@[\w\.-]+\.\w+", "[CORREO]", t)
    t = re.sub(r"\b9\d{8}\b", "[TELEFONO]", t)
    t = re.sub(r"\bDNI\s*\d{8}\b", "DNI [OCULTO]", t, flags=re.I)
    return t


def _perfil_puesto(puesto: str) -> str:
    return " ".join(PUESTOS[puesto]["skills"] * 2)


def _tfidf(textos):
    return TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode", sublinear_tf=True).fit(textos)


def _features(df: pd.DataFrame, vec) -> pd.DataFrame:
    sim = []
    for _, r in df.iterrows():
        v = vec.transform([anonimizar_texto(r["texto_cv"]), _perfil_puesto(r["puesto"])])
        sim.append(float(cosine_similarity(v[0], v[1])[0, 0]))
    f = pd.DataFrame({"similitud": sim, "anios_experiencia": df["anios_experiencia"].values,
                      "nivel_formacion": df["nivel_formacion"].values,
                      "n_certificaciones": df["n_certificaciones"].values})
    f["cumple_exp_min"] = [int(a >= PUESTOS[p]["exp_min"]) for a, p in zip(df["anios_experiencia"], df["puesto"])]
    f["cumple_formacion_min"] = [int(a >= PUESTOS[p]["formacion_min"]) for a, p in zip(df["nivel_formacion"], df["puesto"])]
    return f[COLS]


def entrenar(verbose=True) -> dict:
    df = pd.read_csv(DATA / "curriculos.csv")
    corpus = [anonimizar_texto(t) for t in df["texto_cv"]] + [_perfil_puesto(p) for p in PUESTOS]
    vec = _tfidf(corpus)
    X, y = _features(df, vec), df["preseleccionado_historico"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEMILLA)
    clf = GradientBoostingClassifier(n_estimators=200, max_depth=2, learning_rate=0.08, random_state=SEMILLA).fit(Xtr, ytr)
    proba = clf.predict_proba(Xte)[:, 1]
    pred = (proba >= 0.5).astype(int)
    m = dict(accuracy=accuracy_score(yte, pred), f1=f1_score(yte, pred), roc_auc=roc_auc_score(yte, proba),
             tasa_preseleccion=float(y.mean()),
             importancia={c: float(i) for c, i in zip(COLS, clf.feature_importances_)})
    joblib.dump(dict(vec=vec, clf=clf), MODELOS / "curriculos.joblib")
    (REPORTES / "metricas_curriculos.json").write_text(json.dumps(m, indent=2, ensure_ascii=False))
    if verbose:
        print(f"Selección de currículos -> accuracy={m['accuracy']:.3f}  f1={m['f1']:.3f}  AUC={m['roc_auc']:.3f}")
    return m


def _skills_detectadas(texto: str, puesto: str):
    t = texto.lower()
    req = PUESTOS[puesto]["skills"]
    return [s for s in req if s in t], [s for s in req if s not in t]


def rankear(df: pd.DataFrame, puesto: str, top: int = 10) -> pd.DataFrame:
    """Devuelve el ranking de postulantes (columnas anonimizadas) con puntaje 0-100 y explicación."""
    mod = joblib.load(MODELOS / "curriculos.joblib")
    d = df[df["puesto"] == puesto].copy()
    if d.empty:
        return d
    f = _features(d, mod["vec"])
    p = mod["clf"].predict_proba(f)[:, 1]
    d["puntaje"] = (100 * (0.7 * p + 0.3 * f["similitud"].values / max(f["similitud"].max(), 1e-9))).round(1)
    det = [_skills_detectadas(t, puesto) for t in d["texto_cv"]]
    d["habilidades_coinciden"] = [", ".join(a) for a, _ in det]
    d["habilidades_faltan"] = [", ".join(b) for _, b in det]
    d["cumple_requisitos_minimos"] = f["cumple_exp_min"].values & f["cumple_formacion_min"].values
    cols = ["id_postulante", "puntaje", "anios_experiencia", "nivel_formacion", "n_certificaciones",
            "cumple_requisitos_minimos", "habilidades_coinciden", "habilidades_faltan"]
    return d.sort_values("puntaje", ascending=False)[cols].head(top).reset_index(drop=True)

if __name__ == "__main__":
    entrenar()
