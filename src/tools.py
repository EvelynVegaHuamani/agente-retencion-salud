"""Las 6 tools personalizadas del agente de retención.

- Cada tool hace UNA cosa y devuelve un dict: {"ok": bool, ...}.
- Nunca lanzan excepciones al agente: devuelven {"ok": False, "error": ...}.
- Minimización de datos: condición crónica y correo NO se exponen al LLM.
- La acción sensible exige confirmado=True y revalida la elegibilidad.
"""
from datetime import datetime
import csv
from langchain_core.tools import tool

from src import datos
from src.config import LOG_ENVIOS
from src.reglas import evaluar_elegibilidad


def _error(msg: str) -> dict:
    return {"ok": False, "error": msg}


def _no_encontrado(cid: str) -> dict:
    return _error(f"No existe información para el cliente {cid}. No inventes datos; informa al usuario.")


@tool
def obtener_cliente(id_cliente: str) -> dict:
    """Obtiene la ficha comercial de un asegurado: producto, edad, antigüedad, mes de vigencia,
    canal, prima anual y uso de la póliza en los últimos 12 meses.
    Úsala primero cuando el usuario pida analizar a un cliente. Requiere un ID de 6 dígitos."""
    try:
        cid = datos.validar_id(id_cliente)
        c = datos.buscar_fila("clientes.csv", cid)
        if c is None:
            return _no_encontrado(cid)
        return {"ok": True, "id_cliente": cid, "producto": c["producto"], "edad": int(c["edad"]),
                "antiguedad_anios": int(c["antiguedad_anios"]), "mes_vigencia": c["mes_vigencia"],
                "canal_general": c["canal_general"], "prima_anual_soles": float(c["prima_anual_soles"]),
                "estado_poliza": c["estado_poliza"], "n_atenciones_12m": int(c["n_atenciones_12m"]),
                "monto_siniestros_12m": float(c["monto_siniestros_12m"])}
    except datos.ErrorValidacion as e:
        return _error(str(e))
    except Exception as e:
        return _error(f"Error técnico al consultar el cliente: {e}")


@tool
def obtener_segmento(id_cliente: str) -> dict:
    """Obtiene el segmento del asegurado según el modelo de segmentación (K-Prototypes)
    y su descripción. Sirve para personalizar el mensaje de retención."""
    try:
        cid = datos.validar_id(id_cliente)
        s = datos.buscar_fila("segmentos.csv", cid)
        if s is None:
            return _no_encontrado(cid)
        cat = datos.catalogo_segmentos()
        info = cat.loc[cat["id_segmento"] == s["id_segmento"]]
        if info.empty:
            return _error(f"El segmento {s['id_segmento']} no existe en el catálogo.")
        return {"ok": True, "id_cliente": cid, "id_segmento": int(s["id_segmento"]),
                "segmento": info.iloc[0]["segmento"], "descripcion": info.iloc[0]["descripcion"]}
    except datos.ErrorValidacion as e:
        return _error(str(e))
    except Exception as e:
        return _error(f"Error técnico al consultar el segmento: {e}")


@tool
def calcular_riesgo_fuga(id_cliente: str) -> dict:
    """Obtiene el riesgo de NO renovación en la próxima renovación según el modelo predictivo:
    probabilidad, quintil por producto (Q5 = mayor riesgo) y nivel (Bajo/Medio/Alto).
    El riesgo SIEMPRE debe venir de esta tool; nunca lo estimes tú."""
    try:
        cid = datos.validar_id(id_cliente)
        sc = datos.buscar_fila("scores_fuga.csv", cid)
        if sc is None:
            return _no_encontrado(cid)
        return {"ok": True, "id_cliente": cid, "prob_fuga": round(float(sc["prob_fuga"]), 3),
                "quintil": sc["quintil"], "nivel_riesgo": sc["nivel_riesgo"],
                "fecha_score": sc["fecha_score"]}
    except datos.ErrorValidacion as e:
        return _error(str(e))
    except Exception as e:
        return _error(f"Error técnico al consultar el riesgo: {e}")


@tool
def validar_elegibilidad_preventivo(id_cliente: str) -> dict:
    """Evalúa con reglas de negocio si el asegurado es elegible para la invitación al chequeo
    preventivo anual y devuelve los motivos y la acción de retención sugerida.
    Úsala antes de recomendar o enviar cualquier intervención. No decidas tú la elegibilidad."""
    try:
        cid = datos.validar_id(id_cliente)
        c = datos.buscar_fila("clientes.csv", cid)
        sc = datos.buscar_fila("scores_fuga.csv", cid)
        if c is None or sc is None:
            return _no_encontrado(cid)
        return {"ok": True, "id_cliente": cid, **evaluar_elegibilidad(c, sc)}
    except datos.ErrorValidacion as e:
        return _error(str(e))
    except Exception as e:
        return _error(f"Error técnico al evaluar la elegibilidad: {e}")


@tool
def obtener_enlace_chequeo() -> dict:
    """Obtiene el enlace oficial y vigente para agendar el chequeo preventivo anual.
    Nunca construyas ni inventes un enlace: usa siempre esta tool."""
    try:
        e = datos.enlace_vigente("chequeo_preventivo_anual")
        if e is None:
            return _error("No hay un enlace vigente configurado para el chequeo preventivo.")
        return {"ok": True, "url": e["url"]}
    except Exception as e:
        return _error(f"Error técnico al obtener el enlace: {e}")


def _ya_enviado(cid: str) -> bool:
    if not LOG_ENVIOS.exists():
        return False
    with open(LOG_ENVIOS, newline="", encoding="utf-8") as f:
        return any(r["id_cliente"] == cid and r["estado"] == "ENVIADO" for r in csv.DictReader(f))


def _registrar(cid: str, url: str, estado: str) -> None:
    LOG_ENVIOS.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not LOG_ENVIOS.exists()
    with open(LOG_ENVIOS, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha_hora", "id_cliente", "canal", "url", "estado"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), cid, "email", url, estado])


@tool
def enviar_invitacion_preventivo(id_cliente: str, confirmado: bool = False) -> dict:
    """ACCIÓN SENSIBLE (simulada): envía al asegurado la invitación al chequeo preventivo anual.
    Solo úsala con confirmado=True cuando el usuario haya confirmado EXPLÍCITAMENTE el envío
    en su último mensaje. Si no hay confirmación, pide confirmación al usuario en vez de llamarla."""
    try:
        cid = datos.validar_id(id_cliente)
        if not confirmado:
            return {"ok": False, "requiere_confirmacion": True,
                    "mensaje": f"El envío al cliente {cid} requiere confirmación explícita del usuario."}
        c = datos.buscar_fila("clientes.csv", cid)
        sc = datos.buscar_fila("scores_fuga.csv", cid)
        if c is None or sc is None:
            return _no_encontrado(cid)
        regla = evaluar_elegibilidad(c, sc)
        if not regla["elegible"]:
            return _error(f"No se envió: el cliente no es elegible. Motivos: {' '.join(regla['motivos'])}")
        if _ya_enviado(cid):
            return _error(f"No se envió: el cliente {cid} ya recibió la invitación (evita duplicados).")
        e = datos.enlace_vigente("chequeo_preventivo_anual")
        if e is None:
            return _error("No se envió: no hay un enlace vigente.")
        _registrar(cid, e["url"], "ENVIADO")
        return {"ok": True, "id_cliente": cid, "estado": "ENVIADO (simulado)", "canal": "email",
                "url": e["url"], "mensaje": "Invitación registrada en logs/envios.csv"}
    except datos.ErrorValidacion as e:
        return _error(str(e))
    except Exception as e:
        return _error(f"Error técnico al enviar la invitación: {e}")


TOOLS = [obtener_cliente, obtener_segmento, calcular_riesgo_fuga,
         validar_elegibilidad_preventivo, obtener_enlace_chequeo, enviar_invitacion_preventivo]
