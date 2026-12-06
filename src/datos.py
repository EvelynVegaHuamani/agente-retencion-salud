"""Capa de acceso a datos (CSV cacheados) y validación. En producción se reemplaza por BD/API."""
from functools import lru_cache
import re
import pandas as pd
from src.config import DATA_DIR, LONGITUD_ID


class ErrorValidacion(ValueError):
    """Entrada inválida."""


@lru_cache(maxsize=None)
def _leer(nombre: str) -> pd.DataFrame:
    ruta = DATA_DIR / nombre
    if not ruta.exists():
        raise FileNotFoundError(f"No se encontró {ruta}. Ejecuta primero generar_dataset.py")
    return pd.read_csv(ruta, dtype={"id_cliente": str})


def validar_id(id_cliente) -> str:
    cid = str(id_cliente).strip()
    if not re.fullmatch(rf"\d{{{LONGITUD_ID}}}", cid):
        raise ErrorValidacion(
            f"ID inválido '{id_cliente}'. Debe tener exactamente {LONGITUD_ID} dígitos numéricos.")
    return cid


def buscar_fila(nombre_csv: str, id_cliente: str) -> dict | None:
    df = _leer(nombre_csv)
    fila = df.loc[df["id_cliente"] == id_cliente]
    return None if fila.empty else fila.iloc[0].to_dict()


def catalogo_segmentos() -> pd.DataFrame:
    return _leer("cat_segmentos.csv")


def enlace_vigente(tipo: str) -> dict | None:
    df = _leer("enlaces.csv")
    fila = df[(df["tipo"] == tipo) & (df["vigente"])]
    return None if fila.empty else fila.iloc[0].to_dict()
