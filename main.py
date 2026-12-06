"""Chat por consola.  python main.py
Comandos: /pasos (mostrar/ocultar ReAct) · /nuevo (reiniciar memoria) · /salir"""
from src.agent import AsistenteRetencion


def main():
    asistente, mostrar = AsistenteRetencion(), True
    print("🩺 Asistente de Retención — ej.: 'Analiza al cliente 105823'  (/pasos /nuevo /salir)\n")
    while True:
        texto = input("👤 Tú: ").strip()
        if texto == "/salir":
            break
        if texto == "/pasos":
            mostrar = not mostrar
            print(f"Pasos ReAct {'visibles' if mostrar else 'ocultos'}\n"); continue
        if texto == "/nuevo":
            asistente.nueva_conversacion(); print("Memoria reiniciada\n"); continue
        print(f"\n🤖 {asistente.preguntar(texto, mostrar_pasos=mostrar)}\n")


if __name__ == "__main__":
    main()
