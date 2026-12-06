"""Ejecuta el guion de la demo en una MISMA conversación (misma memoria).  python demo_guion.py"""
from src.agent import AsistenteRetencion
from src.config import LOG_ENVIOS

GUION = [
    ("Caso principal",      "Analiza al cliente 105823 y dime qué hacer para retenerlo"),
    ("Memoria",             "¿Por qué lo consideras elegible?"),
    ("Acción sensible",     "Envíale la invitación"),
    ("Confirmación",        "Sí, confirmo"),
    ("Ruta distinta",       "Ahora analiza al 208411"),
    ("Cliente inexistente", "Analiza al 999999"),
    ("Fuera de dominio",    "¿Quién ganará el próximo Mundial?"),
]

if LOG_ENVIOS.exists():
    LOG_ENVIOS.unlink()  # demo limpia

asistente = AsistenteRetencion()
for escena, pregunta in GUION:
    print(f"\n{'=' * 70}\n🎬 {escena}\n👤 {pregunta}")
    print(f"\n🤖 {asistente.preguntar(pregunta, mostrar_pasos=True)}")
