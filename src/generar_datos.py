"""Generación de datos SIMULADOS (sintéticos) para entrenar los modelos.

En un despliegue real estos datasets se reemplazan por el historial exportado del
sistema de trámite documentario (mesa de partes) y del área de Recursos Humanos.
"""
import random
import numpy as np
import pandas as pd
from .config import CATALOGO, DATA, SEMILLA

# --------------------------------------------------------------------------- trámites
def generar_tramites(n: int = 4000) -> pd.DataFrame:
    rng = np.random.default_rng(SEMILLA)
    tipos = list(CATALOGO)
    pesos = np.array([14, 6, 8, 7, 18, 7, 12, 7, 9, 7, 5], dtype=float)
    pesos /= pesos.sum()
    filas = []
    for _ in range(n):
        tipo = rng.choice(tipos, p=pesos)
        area, base, ndoc, critico, plazo, tasa = CATALOGO[tipo]
        canal = rng.choice(["Presencial", "Mesa de partes virtual", "Web"], p=[0.6, 0.3, 0.1])
        solicitante = rng.choice(
            ["Persona natural", "Persona jurídica", "Adulto mayor", "Persona con discapacidad"],
            p=[0.65, 0.2, 0.1, 0.05],
        )
        p_falta = {"Presencial": 0.13, "Mesa de partes virtual": 0.08, "Web": 0.05}[canal]
        faltantes = int(rng.binomial(ndoc, p_falta))
        mes = int(rng.integers(1, 13))
        dia = int(rng.integers(0, 5))
        hora = int(rng.integers(8, 17))
        carga = int(rng.poisson(22 + 0.9 * base) + (6 if mes in (1, 2, 12) else 0))
        espera = int(rng.integers(0, 16))
        vulnerable = solicitante in ("Adulto mayor", "Persona con discapacidad")

        # tiempo real de atención (días) -> variable objetivo de regresión
        t = base * (1 + 0.004 * carga) + 2.5 * faltantes + (2 if solicitante == "Persona jurídica" else 0)
        t += 1.5 if canal == "Presencial" else 0
        t -= 1.0 if vulnerable else 0
        t += rng.normal(0, 0.12 * base)
        tiempo = round(max(1.0, t), 1)

        # error documental -> variable objetivo de clasificación binaria
        logit = -3.0 + 0.95 * faltantes + 0.35 * (canal == "Presencial") + 0.3 * (hora >= 15) + 0.04 * ndoc
        p_err = 1 / (1 + np.exp(-logit))
        error = int(rng.random() < p_err)

        # prioridad (puntaje latente + ruido) -> variable objetivo multiclase
        score = 2.0 * critico + 1.5 * vulnerable + 1.2 * (plazo <= 10) + 0.05 * carga + 0.22 * espera
        score += rng.normal(0, 0.7)
        filas.append(dict(
            tipo_tramite=tipo, area=area, canal=canal, solicitante=solicitante,
            n_docs_requeridos=ndoc, n_docs_faltantes=faltantes, mes=mes, dia_semana=dia,
            hora_ingreso=hora, carga_area=carga, dias_en_espera=espera, plazo_legal_dias=plazo,
            critico=critico, monto_tasa=tasa, _score=score, tiempo_atencion_dias=tiempo,
            error_documental=error,
        ))
    df = pd.DataFrame(filas)
    q1, q2 = df["_score"].quantile([0.50, 0.80])
    df["prioridad"] = np.where(df["_score"] >= q2, "Alta", np.where(df["_score"] >= q1, "Media", "Baja"))
    df["retraso"] = (df["tiempo_atencion_dias"] > df["plazo_legal_dias"]).astype(int)
    return df.drop(columns="_score")

# --------------------------------------------------------------------------- documentos (texto)
_NUCLEOS = {
    "Licencia de funcionamiento": ["licencia de funcionamiento para una bodega", "licencia de funcionamiento de mi restaurante", "autorización para abrir un negocio comercial", "licencia para local de venta de abarrotes"],
    "Licencia de edificación": ["licencia de edificación para construir una vivienda de dos pisos", "permiso de construcción y ampliación de mi casa", "licencia de obra nueva con planos y memoria descriptiva", "licencia para remodelación de edificio"],
    "Certificado de zonificación": ["certificado de zonificación y compatibilidad de uso", "constancia de zonificación del lote", "certificado de parámetros urbanísticos", "documento de zonificación para mi predio"],
    "Inspección técnica de seguridad (ITSE)": ["inspección técnica de seguridad en edificaciones", "certificado de seguridad de defensa civil para mi local", "inspección ITSE por riesgo de incendio", "evaluación de seguridad, extintores y salidas de emergencia"],
    "Copia certificada de partida": ["copia certificada de partida de nacimiento", "copia certificada del acta de matrimonio", "partida de defunción certificada", "copia literal de acta del registro civil"],
    "Constancia de posesión": ["constancia de posesión de mi lote", "constancia de posesión para solicitar servicios básicos de agua y luz", "documento que acredite posesión de terreno", "constancia de posesión y verificación de predio"],
    "Fraccionamiento de arbitrios": ["fraccionamiento de la deuda de arbitrios municipales", "pago en cuotas de arbitrios atrasados", "reprogramación de deuda tributaria", "convenio de pago de impuesto predial y arbitrios"],
    "Permiso para eventos": ["permiso para realizar un evento social con música", "autorización para evento público en la plaza", "permiso temporal para feria y actividad cultural", "autorización para cerrar una calle por una fiesta"],
    "Registro de vehículo menor": ["registro y empadronamiento de mototaxi", "tarjeta de circulación de vehículo menor", "autorización para operar moto lineal de transporte", "renovación de empadronamiento de mototaxi"],
    "Reclamo o queja de servicio": ["queja por mal servicio de recojo de basura", "reclamo por alumbrado público deficiente", "queja contra un servidor por mala atención", "reclamo por cobro indebido y demora en la atención"],
    "Acceso a información pública": ["acceso a información pública sobre el presupuesto municipal", "copia de las actas de sesión de concejo", "información sobre contratos de obras públicas", "solicitud de transparencia sobre gastos de la gestión"],
}
_INI = ["Solicito", "Por medio de la presente solicito", "Me dirijo a usted para solicitar", "Quisiera tramitar", "Requiero"]
_FIN = ["Adjunto copia de mi DNI.", "Adjunto los requisitos del TUPA.", "Agradezco su pronta atención.", "Quedo atento a su respuesta.", "Adjunto el recibo de pago por derecho de trámite."]
_LUG = ["en el distrito de Yau", "en el cercado de la ciudad", "en el barrio San Juan", "en la urbanización Los Pinos", "cerca del mercado central", "en la avenida Progreso"]

def generar_documentos(n_por_tipo: int = 120) -> pd.DataFrame:
    rnd = random.Random(SEMILLA)
    filas = []
    tipos = list(_NUCLEOS)
    for tipo in tipos:
        for _ in range(n_por_tipo):
            # 10 % de solicitudes ambiguas: el núcleo pertenece a otro trámite (ruido realista)
            origen = rnd.choice([t for t in tipos if t != tipo]) if rnd.random() < 0.10 else tipo
            texto = f"{rnd.choice(_INI)} {rnd.choice(_NUCLEOS[origen])} {rnd.choice(_LUG)}. {rnd.choice(_FIN)}"
            filas.append(dict(texto=texto, tipo_tramite=tipo, area=CATALOGO[tipo][0]))
    return pd.DataFrame(filas).sample(frac=1, random_state=SEMILLA).reset_index(drop=True)

# --------------------------------------------------------------------------- currículos
PUESTOS = {
    "Analista de Trámite Documentario": dict(skills=["gestión documental", "archivo", "mesa de partes", "ley 27444", "redacción administrativa", "excel", "atención al ciudadano"], exp_min=2, formacion_min=1),
    "Asistente Administrativo": dict(skills=["ofimática", "excel", "word", "atención al público", "archivo", "redacción", "organización"], exp_min=1, formacion_min=0),
    "Técnico en Sistemas": dict(skills=["soporte técnico", "redes", "python", "sql", "mantenimiento de equipos", "windows server", "base de datos"], exp_min=2, formacion_min=0),
    "Especialista en Rentas": dict(skills=["tributación municipal", "predial", "arbitrios", "excel avanzado", "cobranza coactiva", "sistema tributario", "contabilidad"], exp_min=3, formacion_min=2),
    "Inspector de Defensa Civil": dict(skills=["itse", "seguridad en edificaciones", "gestión de riesgos", "normativa indeci", "inspección técnica", "seguridad y salud", "planos"], exp_min=3, formacion_min=2),
}
_RUIDO = ["liderazgo", "trabajo en equipo", "inglés básico", "marketing", "diseño gráfico", "ventas", "atención telefónica", "conducción", "redes sociales", "oratoria", "fotografía", "logística"]
FORMACION = ["Técnico", "Bachiller", "Titulado", "Maestría"]

def generar_curriculos(n: int = 600) -> pd.DataFrame:
    rnd = random.Random(SEMILLA)
    rng = np.random.default_rng(SEMILLA)
    filas = []
    for i in range(1, n + 1):
        puesto = rnd.choice(list(PUESTOS))
        req = PUESTOS[puesto]
        calidad = rng.beta(2, 2.2)                      # habilidad latente del postulante
        k = int(round(calidad * len(req["skills"])))
        skills = rnd.sample(req["skills"], k) + rnd.sample(_RUIDO, rnd.randint(1, 4))
        rnd.shuffle(skills)
        exp = int(np.clip(rng.normal(1 + 7 * calidad, 1.5), 0, 15))
        form = int(np.clip(round(rng.normal(1 + 1.4 * calidad, 0.8)), 0, 3))
        cert = int(np.clip(rng.poisson(0.5 + 2.5 * calidad), 0, 6))
        texto = (f"Profesional {FORMACION[form].lower()} con {exp} años de experiencia. "
                 f"Conocimientos y experiencia en: {', '.join(skills)}. "
                 f"Cuenta con {cert} certificaciones. Contacto: 9{rnd.randint(10000000, 99999999)} "
                 f"correo postulante{i}@mail.com DNI {rnd.randint(40000000, 79999999)}.")
        score = 0.55 * calidad + 0.02 * exp + 0.04 * form + 0.02 * cert + rng.normal(0, 0.07)
        filas.append(dict(id_postulante=f"P{i:04d}", puesto=puesto, anios_experiencia=exp,
                          nivel_formacion=form, n_certificaciones=cert, texto_cv=texto, _score=score))
    df = pd.DataFrame(filas)
    umbral = df["_score"].quantile(0.70)
    df["preseleccionado_historico"] = (df["_score"] >= umbral).astype(int)
    return df.drop(columns="_score")

def generar_todo():
    generar_tramites().to_csv(DATA / "tramites_historicos.csv", index=False)
    generar_documentos().to_csv(DATA / "documentos_texto.csv", index=False)
    generar_curriculos().to_csv(DATA / "curriculos.csv", index=False)
    print("✔ Datasets generados en", DATA)

if __name__ == "__main__":
    generar_todo()
