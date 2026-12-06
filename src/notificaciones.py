"""Sistema de alertas al ciudadano. Los envíos se simulan y se registran en la BD (auditable).

Para producción basta reemplazar `_enviar` por un proveedor real (SMTP, SMS o WhatsApp Business API).
"""
from datetime import datetime

PLANTILLAS = {
    "Recibido": "Su trámite {codigo} ({tipo}) fue recibido. Prioridad asignada: {prioridad}. Tiempo estimado: {dias} días.",
    "En revisión": "Su trámite {codigo} está en revisión por el área de {area}.",
    "Observado": "Su trámite {codigo} tiene observaciones: {detalle}. Subsánelas para continuar la atención.",
    "En evaluación": "Su trámite {codigo} pasó a evaluación técnica en {area}.",
    "Aprobado": "¡Buenas noticias! Su trámite {codigo} fue APROBADO. Pronto podrá recogerlo.",
    "Rechazado": "Su trámite {codigo} fue rechazado. Motivo: {detalle}. Puede presentar recurso de reconsideración.",
    "Entregado": "Su trámite {codigo} fue entregado. Gracias por usar los servicios de la Municipalidad de Yau.",
    "Alerta retraso": "Su trámite {codigo} podría demorar más de lo previsto. Estamos priorizando su atención.",
}


def construir_mensaje(estado: str, **datos) -> str:
    datos.setdefault("detalle", "sin detalle")
    return PLANTILLAS[estado].format(**datos)


def _enviar(canal: str, contacto: str, mensaje: str) -> bool:
    # Simulación: en producción llamar aquí al proveedor de SMS / correo / WhatsApp.
    print(f"   📨 [{canal} -> {contacto}] {mensaje}")
    return True


def notificar(con, codigo: str, canal: str, contacto: str, estado: str, **datos) -> str:
    msg = construir_mensaje(estado, codigo=codigo, **datos)
    _enviar(canal, contacto, msg)
    con.execute("INSERT INTO notificaciones(codigo, fecha, canal, mensaje) VALUES (?,?,?,?)",
                (codigo, datetime.now().isoformat(timespec="seconds"), canal, msg))
    return msg
