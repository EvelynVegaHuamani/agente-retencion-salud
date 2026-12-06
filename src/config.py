"""Rutas y parámetros de negocio centralizados."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LOG_ENVIOS = ROOT / "logs" / "envios.csv"

MES_INTERVENCION = "M8"
QUINTILES_OBJETIVO = ("Q4", "Q5")
LONGITUD_ID = 6
