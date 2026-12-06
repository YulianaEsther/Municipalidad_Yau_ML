"""Clasificador de documentos de texto (mesa de partes): enruta la solicitud al trámite y área correctos."""
import json
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from .config import CATALOGO, DATA, MODELOS, REPORTES, SEMILLA


def entrenar(verbose=True) -> dict:
    df = pd.read_csv(DATA / "documentos_texto.csv")
    Xtr, Xte, ytr, yte = train_test_split(df["texto"], df["tipo_tramite"], test_size=0.2,
                                          stratify=df["tipo_tramite"], random_state=SEMILLA)
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode", min_df=2)),
        ("clf", LogisticRegression(max_iter=2000, C=5.0)),
    ])
    pipe.fit(Xtr, ytr)
    pred = pipe.predict(Xte)
    m = dict(accuracy=accuracy_score(yte, pred), f1_macro=f1_score(yte, pred, average="macro"),
             reporte=classification_report(yte, pred, output_dict=True, zero_division=0))
    joblib.dump(pipe, MODELOS / "documentos.joblib")
    (REPORTES / "metricas_documentos.json").write_text(json.dumps(m, indent=2, ensure_ascii=False))
    if verbose:
        print(f"Clasificador de documentos -> accuracy={m['accuracy']:.3f}  f1_macro={m['f1_macro']:.3f}")
    return m


def clasificar(texto: str) -> dict:
    pipe = joblib.load(MODELOS / "documentos.joblib")
    proba = pipe.predict_proba([texto])[0]
    i = int(proba.argmax())
    tipo = str(pipe.classes_[i])
    return dict(tipo_tramite=tipo, area=CATALOGO[tipo][0], confianza=float(proba[i]),
                requiere_revision_humana=bool(proba[i] < 0.60))

if __name__ == "__main__":
    entrenar()
