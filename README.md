[README.md](https://github.com/user-attachments/files/35925337/README.md)
# 🩺 Agente de Retención en Seguros de Salud

Agente ReAct construido con `create_agent` (LangChain) que ayuda a los asesores de retención a analizar asegurados antes de su renovación. Combina el **riesgo de fuga** (modelo ML) con la **segmentación** (K-Prototypes) y ejecuta, con confirmación, una **intervención preventiva**.

> Proyecto integrador M2 · Especialización en Arquitectura de IA Generativa
> ⚠️ Todos los datos son **sintéticos**. No contiene información real de asegurados.

## 1. Problema de negocio
- Parte de los asegurados no renueva su póliza y la fuga se detecta tarde.
- Analizar cada caso es manual: hay que consultar la ficha, el riesgo, el segmento y las reglas en fuentes distintas.
- Las acciones de retención no siempre se personalizan según el perfil del cliente.

**Objetivo:** que el asesor obtenga en segundos un diagnóstico y una acción recomendada, y pueda ejecutarla de forma controlada.

## 2. Arquitectura

```
Asesor → Validación de entrada → Agente ReAct (create_agent + LLM + system prompt)
                                     │  ↕ Memoria (InMemorySaver · thread_id)
                                     ▼
   obtener_cliente · obtener_segmento · calcular_riesgo_fuga
   validar_elegibilidad_preventivo · obtener_enlace_chequeo
   enviar_invitacion_preventivo (acción sensible, requiere confirmación)
                                     ▼
                   Datos sintéticos (CSV) → Respuesta
```
<img width="4032" height="1531" alt="image" src="https://github.com/user-attachments/assets/051e0fea-3b79-45f4-902a-9d9c4c3d63d4" />


**Principio de diseño:** el modelo de ML predice, las reglas validan, el LLM orquesta y explica, y el humano confirma.

### ¿Por qué agente y no workflow?
La ruta cambia según el caso: a un cliente elegible se le propone la invitación, a uno que corresponde a otro programa se le deriva a continuidad de cuidado, a uno que ya hizo su chequeo se le hace un contacto de valor y uno de riesgo bajo no requiere intervención.

### Componentes que no se usaron (mínima complejidad)
| Componente | Motivo |
|---|---|
| Dispatcher | Todas las consultas pertenecen al mismo dominio |
| Workflow fijo | La secuencia de pasos depende de cada cliente |
| RAG | No hay un corpus documental; los datos son estructurados |
| Multi-agente | Un agente con 6 tools es suficiente |

## 3. Tools
| Tool | Función |
|---|---|
| `obtener_cliente` | Ficha comercial (no expone datos de salud ni correo) |
| `obtener_segmento` | Segmento del modelo K-Prototypes |
| `calcular_riesgo_fuga` | Probabilidad y quintil de no renovación |
| `validar_elegibilidad_preventivo` | Reglas determinísticas de negocio |
| `obtener_enlace_chequeo` | Enlace vigente (evita URLs inventadas) |
| `enviar_invitacion_preventivo` | Envío simulado: exige confirmación, revalida la elegibilidad y bloquea duplicados |

**Regla de elegibilidad:** póliza activa, mes M8, sin condición crónica, sin chequeo en el año y riesgo Q4–Q5.

## 4. Controles
- Validación de la entrada y del ID
- Errores controlados en las tools (`{"ok": false}`)
- El agente no inventa datos
- Control de temas fuera del dominio
- Confirmación antes del envío
- Mensaje de fallback y límite de pasos del agente

## 5. Estructura
```
├── data/              CSV sintéticos + DICCIONARIO_DATOS.md
├── src/
│   ├── config.py      parámetros de negocio
│   ├── datos.py       acceso a datos y validación
│   ├── reglas.py      elegibilidad determinística
│   ├── tools.py       6 tools
│   ├── prompts.py     system prompt y fallback
│   └── agent.py       create_agent + memoria
├── tests/test_tools.py
├── generar_dataset.py
├── main.py            chat por consola
├── demo_guion.py      guion de la demo
├── requirements.txt
└── .env.example
```

## 6. Cómo ejecutar
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # agrega tu API key
python -m tests.test_tools      # pruebas sin LLM
python demo_guion.py            # demo completa
python main.py                  # chat libre
```

## 7. Clientes de demo
| ID | Resultado esperado |
|---|---|
| 105823 | Elegible → propone la invitación y pide confirmación |
| 208411 | Corresponde otro programa → continuidad de cuidado |
| 310577 | Ya hizo su chequeo → contacto de valor |
| 412900 | Riesgo bajo → sin intervención prioritaria |
| 999999 | No existe → no inventa datos |

## 8. Limitaciones y mejoras futuras
- Los scores y segmentos son simulados; en producción, la tool consumiría el modelo real.
- La memoria es en RAM y se pierde al cerrar; podría pasar a una base persistente.
- El envío es simulado; podría integrarse con un canal real de correo o WhatsApp.
- Mejoras: trazas y evaluación con LangSmith, interfaz web y medición del impacto en la tasa de renovación con grupo de control.
