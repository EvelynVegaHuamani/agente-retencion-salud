"""Pruebas de las tools SIN LLM. Ejecutar desde la raíz:  python -m tests.test_tools"""
from src.config import LOG_ENVIOS
from src.tools import (obtener_cliente, obtener_segmento, calcular_riesgo_fuga,
                       validar_elegibilidad_preventivo, obtener_enlace_chequeo,
                       enviar_invitacion_preventivo)

if LOG_ENVIOS.exists():
    LOG_ENVIOS.unlink()

def chk(nombre, cond):
    print(("✅" if cond else "❌"), nombre)
    assert cond, nombre

r = obtener_cliente.invoke({"id_cliente": "105823"})
chk("cliente existe", r["ok"] and r["mes_vigencia"] == "M8")
chk("no expone dato crónico ni correo", "condicion_cronica" not in r and "email_ficticio" not in r)
chk("cliente inexistente", not obtener_cliente.invoke({"id_cliente": "999999"})["ok"])
chk("ID inválido", "inválido" in obtener_cliente.invoke({"id_cliente": "12ab"})["error"])
chk("segmento", obtener_segmento.invoke({"id_cliente": "105823"})["segmento"] == "Preventivo de bajo uso")
chk("riesgo Q5", calcular_riesgo_fuga.invoke({"id_cliente": "105823"})["quintil"] == "Q5")
chk("105823 elegible", validar_elegibilidad_preventivo.invoke({"id_cliente": "105823"})["elegible"])
r = validar_elegibilidad_preventivo.invoke({"id_cliente": "208411"})
chk("208411 -> continuidad de cuidado", not r["elegible"] and "continuidad" in r["accion_sugerida"])
chk("208411 no revela 'crónic'", "crónic" not in str(r).lower())
r = validar_elegibilidad_preventivo.invoke({"id_cliente": "310577"})
chk("310577 ya hizo chequeo -> contacto de valor", not r["elegible"] and "valor" in r["accion_sugerida"])
r = validar_elegibilidad_preventivo.invoke({"id_cliente": "412900"})
chk("412900 riesgo bajo", not r["elegible"] and "Sin intervención" in r["accion_sugerida"])
chk("enlace", obtener_enlace_chequeo.invoke({})["ok"])
chk("envío sin confirmación bloqueado",
    enviar_invitacion_preventivo.invoke({"id_cliente": "105823"}).get("requiere_confirmacion"))
chk("envío a no elegible bloqueado",
    not enviar_invitacion_preventivo.invoke({"id_cliente": "208411", "confirmado": True})["ok"])
chk("envío confirmado OK",
    enviar_invitacion_preventivo.invoke({"id_cliente": "105823", "confirmado": True})["ok"])
chk("duplicado bloqueado",
    not enviar_invitacion_preventivo.invoke({"id_cliente": "105823", "confirmado": True})["ok"])
LOG_ENVIOS.unlink()
print("\nTodas las pruebas pasaron.")
