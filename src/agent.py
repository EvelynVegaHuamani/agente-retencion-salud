"""Agente ReAct con create_agent (LangChain v1).

Usuario -> validación de entrada -> Agente ReAct (LLM + tools) <-> Memoria -> Respuesta
"""
import os
import uuid
from dotenv import load_dotenv
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from src.prompts import SYSTEM_PROMPT, FALLBACK
from src.tools import TOOLS

load_dotenv()

MAX_CARACTERES = 500   # validación de entrada
MAX_PASOS = 12         # tope del ciclo ReAct (evita bucles y costo excesivo)


def construir_agente(checkpointer=None):
    """Ensambla las 4 piezas: modelo + tools + system prompt + memoria."""
    return create_agent(
        model=os.getenv("MODELO_LLM", "openai:gpt-4o-mini"),
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=checkpointer or InMemorySaver(),  # guarda el historial por thread_id
    )


def validar_entrada(texto: str) -> str | None:
    """Control barato previo al LLM. Devuelve un mensaje de error o None si es válida."""
    if not texto or not texto.strip():
        return "Escribe una consulta. Ejemplo: 'Analiza al cliente 105823'."
    if len(texto) > MAX_CARACTERES:
        return f"La consulta es muy larga (máximo {MAX_CARACTERES} caracteres)."
    return None


class AsistenteRetencion:
    """Una sesión = un thread_id = una memoria conversacional."""

    def __init__(self, agente=None, thread_id: str | None = None):
        self.agente = agente or construir_agente()
        self.thread_id = thread_id or str(uuid.uuid4())

    @property
    def config(self) -> dict:
        return {"configurable": {"thread_id": self.thread_id},
                "recursion_limit": MAX_PASOS * 2 + 1}

    def preguntar(self, texto: str, mostrar_pasos: bool = False) -> str:
        error = validar_entrada(texto)
        if error:
            return error
        try:
            resultado = self.agente.invoke(
                {"messages": [{"role": "user", "content": texto.strip()}]}, config=self.config)
            if mostrar_pasos:
                imprimir_pasos(resultado["messages"])
            return resultado["messages"][-1].content or FALLBACK
        except Exception as e:  # error del LLM, de red, límite de pasos, etc.
            print(f"[log] Error del agente: {type(e).__name__}: {e}")
            return FALLBACK

    def nueva_conversacion(self) -> None:
        self.thread_id = str(uuid.uuid4())


def imprimir_pasos(mensajes) -> None:
    """Muestra el ciclo ReAct (Acción -> Observación) del último turno."""
    inicio = max(i for i, m in enumerate(mensajes) if m.type == "human")
    for m in mensajes[inicio + 1:]:
        if m.type == "ai" and getattr(m, "tool_calls", None):
            for tc in m.tool_calls:
                print(f"   🔧 Acción: {tc['name']}({tc['args']})")
        elif m.type == "tool":
            print(f"   👁️  Observación: {str(m.content)[:150]}")
