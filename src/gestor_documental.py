"""Gestor documental: registro de trámites en SQLite, flujo de estados, cola priorizada y alertas."""
import sqlite3
from datetime import datetime
import pandas as pd

from .config import CATALOGO, DB_PATH, TRANSICIONES
from . import modelo_tramites
from .notificaciones import notificar

ESQUEMA = """
CREATE TABLE IF NOT EXISTS tramites(
  codigo TEXT PRIMARY KEY, fecha_registro TEXT, solicitante TEXT, contacto TEXT, canal_notif TEXT,
  tipo_tramite TEXT, area TEXT, canal TEXT, perfil TEXT, n_docs_requeridos INT, n_docs_faltantes INT,
  prioridad TEXT, prob_alta REAL, dias_estimados REAL, prob_error REAL, plazo_legal INT,
  estado TEXT, observacion TEXT, fecha_actualizacion TEXT);
CREATE TABLE IF NOT EXISTS historial(id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT, estado TEXT, fecha TEXT, detalle TEXT);
CREATE TABLE IF NOT EXISTS notificaciones(id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT, fecha TEXT, canal TEXT, mensaje TEXT);
"""
PRIORIDAD_ORDEN = "CASE prioridad WHEN 'Alta' THEN 0 WHEN 'Media' THEN 1 ELSE 2 END"


def conectar():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def _ahora():
    return datetime.now().isoformat(timespec="seconds")


def registrar_tramite(solicitante, contacto, tipo_tramite, canal="Presencial", perfil="Persona natural",
                      n_docs_faltantes=0, canal_notif="SMS", dias_en_espera=0) -> dict:
    if tipo_tramite not in CATALOGO:
        raise ValueError(f"Trámite no reconocido: {tipo_tramite}")
    area, base, ndoc, critico, plazo, tasa = CATALOGO[tipo_tramite]
    now = datetime.now()
    with conectar() as con:
        carga = con.execute("SELECT COUNT(*) FROM tramites WHERE area=? AND estado NOT IN ('Entregado','Rechazado')",
                            (area,)).fetchone()[0] + 20          # +20 = carga base histórica del área
        reg = dict(tipo_tramite=tipo_tramite, area=area, canal=canal, solicitante=perfil,
                   n_docs_requeridos=ndoc, n_docs_faltantes=n_docs_faltantes, mes=now.month,
                   dia_semana=min(now.weekday(), 4), hora_ingreso=min(max(now.hour, 8), 16),
                   carga_area=carga, dias_en_espera=dias_en_espera, plazo_legal_dias=plazo,
                   critico=critico, monto_tasa=tasa)
        pred = modelo_tramites.predecir(reg)
        # Regla de negocio sobre el ML: si el tiempo estimado supera el plazo legal, se escala un nivel la prioridad
        if pred["dias_estimados"] > plazo and pred["prioridad"] != "Alta":
            pred["prioridad"] = "Media" if pred["prioridad"] == "Baja" else "Alta"
        n = con.execute("SELECT COUNT(*) FROM tramites").fetchone()[0] + 1
        codigo = f"YAU-{now.year}-{n:05d}"
        estado = "Observado" if n_docs_faltantes > 0 else "Recibido"
        obs = f"faltan {n_docs_faltantes} documento(s) requerido(s)" if n_docs_faltantes else ""
        con.execute("INSERT INTO tramites VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (codigo, _ahora(), solicitante, contacto, canal_notif, tipo_tramite, area, canal, perfil,
                     ndoc, n_docs_faltantes, pred["prioridad"], pred["prob_alta"], pred["dias_estimados"],
                     pred["prob_error"], plazo, estado, obs, _ahora()))
        con.execute("INSERT INTO historial(codigo, estado, fecha, detalle) VALUES (?,?,?,?)", (codigo, estado, _ahora(), obs or "Registro inicial"))
        notificar(con, codigo, canal_notif, contacto, "Recibido" if estado == "Recibido" else "Observado",
                  tipo=tipo_tramite, prioridad=pred["prioridad"], dias=pred["dias_estimados"], area=area, detalle=obs)
        if pred["dias_estimados"] > plazo:                 # alerta temprana de retraso
            notificar(con, codigo, canal_notif, contacto, "Alerta retraso")
    return dict(codigo=codigo, estado=estado, **pred, area=area, plazo_legal=plazo)


def cambiar_estado(codigo: str, nuevo: str, detalle: str = "") -> None:
    with conectar() as con:
        t = con.execute("SELECT * FROM tramites WHERE codigo=?", (codigo,)).fetchone()
        if t is None:
            raise KeyError(f"No existe el trámite {codigo}")
        if nuevo not in TRANSICIONES[t["estado"]]:
            raise ValueError(f"Transición no permitida: {t['estado']} -> {nuevo}")
        con.execute("UPDATE tramites SET estado=?, observacion=?, fecha_actualizacion=? WHERE codigo=?",
                    (nuevo, detalle, _ahora(), codigo))
        con.execute("INSERT INTO historial(codigo, estado, fecha, detalle) VALUES (?,?,?,?)", (codigo, nuevo, _ahora(), detalle))
        notificar(con, codigo, t["canal_notif"], t["contacto"], nuevo, tipo=t["tipo_tramite"], prioridad=t["prioridad"],
                  dias=t["dias_estimados"], area=t["area"], detalle=detalle or "sin detalle")


def consultar(codigo: str):
    with conectar() as con:
        t = con.execute("SELECT * FROM tramites WHERE codigo=?", (codigo,)).fetchone()
        if t is None:
            return None
        h = [dict(r) for r in con.execute("SELECT estado, fecha, detalle FROM historial WHERE codigo=? ORDER BY id", (codigo,))]
        n = [dict(r) for r in con.execute("SELECT fecha, canal, mensaje FROM notificaciones WHERE codigo=? ORDER BY id", (codigo,))]
    return dict(tramite=dict(t), historial=h, notificaciones=n)


def cola_priorizada(area=None, limite=15) -> pd.DataFrame:
    q = f"""SELECT codigo, tipo_tramite, area, prioridad, ROUND(prob_alta,2) prob_alta, dias_estimados, plazo_legal,
                   ROUND(prob_error,2) prob_error, estado FROM tramites WHERE estado NOT IN ('Entregado','Rechazado','Aprobado')"""
    p = []
    if area:
        q += " AND area=?"; p.append(area)
    q += f" ORDER BY {PRIORIDAD_ORDEN}, prob_alta DESC, (dias_estimados*1.0/plazo_legal) DESC LIMIT {int(limite)}"
    with conectar() as con:
        return pd.read_sql_query(q, con, params=p)


def resumen() -> dict:
    with conectar() as con:
        por_estado = dict(con.execute("SELECT estado, COUNT(*) FROM tramites GROUP BY estado").fetchall())
        por_prio = dict(con.execute("SELECT prioridad, COUNT(*) FROM tramites GROUP BY prioridad").fetchall())
        en_riesgo = con.execute("SELECT COUNT(*) FROM tramites WHERE dias_estimados>plazo_legal AND estado NOT IN ('Entregado','Rechazado')").fetchone()[0]
        total = con.execute("SELECT COUNT(*) FROM tramites").fetchone()[0]
    return dict(total=total, por_estado=por_estado, por_prioridad=por_prio, en_riesgo_retraso=en_riesgo)
