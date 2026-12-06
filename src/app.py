"""Aplicación web (Flask) de la Municipalidad Provincial de Yau: mesa de partes inteligente."""
import pandas as pd
from flask import Flask, redirect, render_template_string, request, url_for, jsonify

from . import gestor_documental as g
from . import modelo_curriculos, modelo_documentos
from .config import CATALOGO, DATA, ESTADOS, TRANSICIONES
from .generar_datos import PUESTOS

app = Flask(__name__)

BASE = """<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Municipalidad de Yau – Trámites inteligentes</title><style>
body{font-family:system-ui,sans-serif;margin:0;background:#f4f6fb;color:#1c2540}
header{background:#12306b;color:#fff;padding:14px 24px;display:flex;gap:24px;align-items:center;flex-wrap:wrap}
header a{color:#cfe0ff;text-decoration:none;font-weight:600} header h1{font-size:18px;margin:0 24px 0 0}
main{max-width:1050px;margin:24px auto;padding:0 16px} .card{background:#fff;border-radius:10px;padding:18px;margin-bottom:18px;box-shadow:0 1px 4px #0001}
table{border-collapse:collapse;width:100%;font-size:14px} th,td{padding:7px 9px;border-bottom:1px solid #e3e7f0;text-align:left} th{background:#eef2fb}
input,select,button{padding:8px 10px;margin:4px 6px 4px 0;border:1px solid #b9c3dc;border-radius:6px;font-size:14px} button{background:#12306b;color:#fff;border:0;cursor:pointer}
.tag{padding:2px 9px;border-radius:12px;font-size:12px;font-weight:700;color:#fff} .Alta{background:#c0392b}.Media{background:#e08e0b}.Baja{background:#2e8b57}
.kpi{display:inline-block;margin-right:28px}.kpi b{font-size:26px;display:block} .msg{background:#eef7ee;border-left:4px solid #2e8b57;padding:10px;margin:8px 0}
</style></head><body><header><h1>🏛️ Municipalidad Provincial de Yau</h1>
<a href="/">Panel</a><a href="/registrar">Registrar trámite</a><a href="/consultar">Consultar estado</a><a href="/curriculos">Selección de currículos</a></header>
<main>{{ body|safe }}</main></body></html>"""


def page(body_tpl, **ctx):
    body = render_template_string(body_tpl, **ctx)
    return render_template_string(BASE, body=body)


def tabla(df):
    if df is None or df.empty:
        return "<p>Sin datos.</p>"
    df = df.copy()
    if "prioridad" in df:
        df["prioridad"] = df["prioridad"].map(lambda p: f'<span class="tag {p}">{p}</span>')
    return df.to_html(index=False, escape=False, border=0)


@app.route("/")
def panel():
    r = g.resumen()
    cola = g.cola_priorizada()
    return page("""<div class="card"><span class="kpi"><b>{{r.total}}</b>Trámites</span>
      <span class="kpi"><b>{{r.en_riesgo_retraso}}</b>En riesgo de retraso</span>
      <span class="kpi"><b>{{r.por_prioridad.get('Alta',0)}}</b>Prioridad alta</span>
      <span class="kpi"><b>{{r.por_estado.get('Observado',0)}}</b>Observados</span></div>
      <div class="card"><h3>Cola priorizada (atender de arriba hacia abajo)</h3>{{t|safe}}</div>""", r=r, t=tabla(cola))


@app.route("/registrar", methods=["GET", "POST"])
def registrar():
    res = clas = None
    if request.method == "POST":
        f = request.form
        texto = f.get("texto", "").strip()
        tipo = f["tipo"]
        if texto and f.get("auto") == "on":                       # clasificación automática del documento
            clas = modelo_documentos.clasificar(texto)
            tipo = clas["tipo_tramite"]
        res = g.registrar_tramite(f["nombre"], f["contacto"], tipo, f["canal"], f["perfil"],
                                  int(f.get("faltantes") or 0), f["canal_notif"])
    return page("""<div class="card"><h3>Registrar trámite (mesa de partes)</h3>
    <form method="post">
      <input name="nombre" placeholder="Nombre del solicitante" required>
      <input name="contacto" placeholder="Celular o correo" required><br>
      <select name="tipo">{% for t in tipos %}<option>{{t}}</option>{% endfor %}</select>
      <select name="canal"><option>Presencial</option><option>Mesa de partes virtual</option><option>Web</option></select>
      <select name="perfil"><option>Persona natural</option><option>Persona jurídica</option><option>Adulto mayor</option><option>Persona con discapacidad</option></select>
      <select name="canal_notif"><option>SMS</option><option>Correo</option><option>WhatsApp</option></select>
      <input name="faltantes" type="number" min="0" value="0" title="Documentos faltantes" style="width:90px"><br>
      <textarea name="texto" rows="3" style="width:100%;margin:6px 0" placeholder="(Opcional) Pegue el texto de la solicitud para clasificarla automáticamente"></textarea>
      <label><input type="checkbox" name="auto"> Clasificar el documento con IA e ignorar el tipo elegido</label><br>
      <button>Registrar</button></form></div>
    {% if clas %}<div class="card"><b>IA de documentos:</b> {{clas.tipo_tramite}} → {{clas.area}} (confianza {{'%.0f'|format(clas.confianza*100)}}%)
      {% if clas.requiere_revision_humana %}<br>⚠️ Baja confianza: requiere revisión humana.{% endif %}</div>{% endif %}
    {% if res %}<div class="card"><h3>Trámite {{res.codigo}} registrado</h3>
      Estado: <b>{{res.estado}}</b> · Prioridad: <span class="tag {{res.prioridad}}">{{res.prioridad}}</span> ·
      Tiempo estimado: <b>{{res.dias_estimados}} días</b> (plazo legal {{res.plazo_legal}}) · Riesgo de error documental: {{'%.0f'|format(res.prob_error*100)}}%</div>{% endif %}""",
        tipos=list(CATALOGO), res=res, clas=clas)


@app.route("/consultar", methods=["GET", "POST"])
def consultar():
    cod = (request.values.get("codigo") or "").strip()
    d = g.consultar(cod) if cod else None
    return page("""<div class="card"><h3>Consulta ciudadana</h3><form method="post"><input name="codigo" placeholder="YAU-2026-00001" value="{{cod}}"><button>Buscar</button></form></div>
    {% if cod and not d %}<div class="card">No se encontró el trámite.</div>{% endif %}
    {% if d %}<div class="card"><h3>{{d.tramite.codigo}} – {{d.tramite.tipo_tramite}}</h3>
      Estado: <b>{{d.tramite.estado}}</b> · Prioridad <span class="tag {{d.tramite.prioridad}}">{{d.tramite.prioridad}}</span> · Estimado: {{d.tramite.dias_estimados}} días
      {% if d.tramite.estado in transiciones and transiciones[d.tramite.estado] %}
      <form method="post" action="/estado/{{d.tramite.codigo}}"><b>Funcionario:</b>
        <select name="estado">{% for e in transiciones[d.tramite.estado] %}<option>{{e}}</option>{% endfor %}</select>
        <input name="detalle" placeholder="Detalle / motivo"><button>Cambiar estado</button></form>{% endif %}
      <h4>Historial</h4><table><tr><th>Fecha</th><th>Estado</th><th>Detalle</th></tr>
      {% for h in d.historial %}<tr><td>{{h.fecha}}</td><td>{{h.estado}}</td><td>{{h.detalle}}</td></tr>{% endfor %}</table>
      <h4>Alertas enviadas al ciudadano</h4>{% for n in d.notificaciones %}<div class="msg">[{{n.canal}}] {{n.mensaje}}</div>{% endfor %}</div>{% endif %}""",
        d=d, cod=cod, transiciones=TRANSICIONES)


@app.post("/estado/<codigo>")
def estado(codigo):
    try:
        g.cambiar_estado(codigo, request.form["estado"], request.form.get("detalle", ""))
    except (ValueError, KeyError) as e:
        return page("<div class='card'>⚠️ {{e}}</div>", e=str(e)), 400
    return redirect(url_for("consultar", codigo=codigo), code=307)


@app.route("/curriculos", methods=["GET", "POST"])
def curriculos():
    puesto = request.form.get("puesto", list(PUESTOS)[0])
    df = pd.read_csv(DATA / "curriculos.csv")
    rank = modelo_curriculos.rankear(df, puesto, top=10)
    return page("""<div class="card"><h3>Preselección de currículos asistida por IA</h3>
      <form method="post"><select name="puesto">{% for p in puestos %}<option {{'selected' if p==puesto}}>{{p}}</option>{% endfor %}</select><button>Ver ranking</button></form>
      <p style="font-size:13px">Datos anonimizados (sin nombre, DNI, contacto, edad ni género). El ranking apoya, <b>no reemplaza</b>, la decisión del comité de selección.</p>
      {{t|safe}}</div>""", puestos=list(PUESTOS), puesto=puesto, t=tabla(rank))


@app.get("/api/cola")
def api_cola():
    return jsonify(g.cola_priorizada(request.args.get("area")).to_dict(orient="records"))


def ejecutar():
    app.run(debug=True, port=5000)

if __name__ == "__main__":
    ejecutar()
