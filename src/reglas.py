"""Reglas de negocio DETERMINÍSTICAS. El LLM nunca decide la elegibilidad."""
from src.config import MES_INTERVENCION, QUINTILES_OBJETIVO


def evaluar_elegibilidad(cliente: dict, score: dict) -> dict:
    motivos = []
    if cliente["estado_poliza"] != "ACTIVA":
        motivos.append("La póliza no está activa.")
    if cliente["mes_vigencia"] != MES_INTERVENCION:
        motivos.append(f"No está en la ventana de intervención ({MES_INTERVENCION}); está en {cliente['mes_vigencia']}.")
    if bool(cliente["condicion_cronica"]):
        motivos.append("Corresponde otro programa (seguimiento de continuidad de cuidado).")
    if bool(cliente["chequeo_preventivo_anio"]):
        motivos.append("Ya realizó su chequeo preventivo este año.")
    if score["quintil"] not in QUINTILES_OBJETIVO:
        motivos.append(f"Su riesgo de fuga ({score['quintil']}) no es prioritario (se priorizan {', '.join(QUINTILES_OBJETIVO)}).")

    elegible = not motivos
    if elegible:
        accion = "Enviar invitación al chequeo preventivo anual."
    elif bool(cliente["condicion_cronica"]) and score["quintil"] in QUINTILES_OBJETIVO:
        accion = "Derivar a contacto de continuidad de cuidado."
    elif bool(cliente["chequeo_preventivo_anio"]) and score["quintil"] in QUINTILES_OBJETIVO:
        accion = "Contacto de valor: recordar beneficios usados y disponibles antes de la renovación."
    elif score["quintil"] not in QUINTILES_OBJETIVO:
        accion = "Sin intervención prioritaria; mantener comunicación regular."
    else:
        accion = "Revisión manual por el equipo de retención."
    return {"elegible": elegible,
            "motivos": motivos or ["Cumple todas las reglas de la intervención preventiva."],
            "accion_sugerida": accion}
