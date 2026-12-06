"""
Genera el dataset SINTÉTICO del proyecto "Agente de retención en seguros de salud".
No contiene datos reales. Reproducible con SEED.
Salidas (carpeta data/): clientes.csv, cat_segmentos.csv, segmentos.csv, scores_fuga.csv, enlaces.csv
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 42
N = 2000
FECHA_SCORE = "2026-12-01"
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(SEED)

# ---------------- 1. Clientes ----------------
ids = rng.choice(np.arange(100000, 499999), size=N, replace=False)
producto = rng.choice(["CANN", "CANC"], size=N, p=[0.8, 0.2])
edad = np.clip(rng.normal(45, 13, N).round(), 18, 80).astype(int)
antig = np.clip(rng.exponential(3, N).round(), 0, 20).astype(int)
mes = rng.integers(1, 13, N)
canal = rng.choice(["CORREDORES", "ALIANZAS", "DIGITAL", "FUERZA DE VENTAS"], N, p=[.45, .2, .15, .2])
base_prima = np.where(producto == "CANN", 900, 1500)
prima = (base_prima * (1 + (edad - 18) / 60) * rng.uniform(0.85, 1.15, N)).round(2)
p_cron = 1 / (1 + np.exp(-(edad - 55) / 8)) * 0.6
cronico = rng.random(N) < p_cron
atenciones = rng.poisson(np.where(cronico, 9, 2.5))
siniestros = (atenciones * rng.gamma(2, 180, N)).round(2)
chequeo = rng.random(N) < np.where(cronico, 0.5, 0.25)

clientes = pd.DataFrame({
    "id_cliente": ids.astype(str), "producto": producto, "edad": edad,
    "antiguedad_anios": antig, "mes_vigencia": [f"M{m}" for m in mes],
    "canal_general": canal, "prima_anual_soles": prima,
    "condicion_cronica": cronico, "chequeo_preventivo_anio": chequeo,
    "n_atenciones_12m": atenciones, "monto_siniestros_12m": siniestros,
    "estado_poliza": "ACTIVA",
})
clientes["email_ficticio"] = "cliente" + clientes["id_cliente"] + "@example.com"

# ---------------- 2. Segmentos (simulan la salida de K-Prototypes) ----------------
cat_seg = pd.DataFrame([
    (1, "Preventivo de bajo uso", "Clientes jóvenes/adultos que casi no usan la póliza; perciben poco valor."),
    (2, "Familias de uso moderado", "Uso regular de consultas y farmacia; sensibles a la prima."),
    (3, "Alto uso crónico", "Uso intensivo por condiciones de largo plazo; valoran la continuidad."),
    (4, "Senior consolidado", "Mayor edad y antigüedad; fidelizados pero sensibles a incrementos."),
    (5, "Nuevos digitales", "Poca antigüedad, canal digital; comparan alternativas con facilidad."),
], columns=["id_segmento", "segmento", "descripcion"])

def asignar_segmento(r):
    if r.condicion_cronica and r.n_atenciones_12m >= 6: return 3
    if r.edad >= 60 and r.antiguedad_anios >= 5: return 4
    if r.antiguedad_anios <= 1 and r.canal_general == "DIGITAL": return 5
    if r.n_atenciones_12m <= 2: return 1
    return 2
segmentos = clientes[["id_cliente"]].copy()
segmentos["id_segmento"] = clientes.apply(asignar_segmento, axis=1)

# ---------------- 3. Score de fuga (simula el modelo ML) ----------------
z = (-1.2 + 0.9 * (clientes.n_atenciones_12m <= 1) - 0.12 * clientes.antiguedad_anios.clip(0, 8)
     + 0.0004 * (clientes.prima_anual_soles - 1000) - 0.6 * clientes.condicion_cronica
     + 0.5 * (clientes.canal_general == "DIGITAL") + rng.normal(0, 0.6, N))
prob = 1 / (1 + np.exp(-z))
scores = pd.DataFrame({"id_cliente": clientes.id_cliente, "producto": clientes.producto,
                       "prob_fuga": prob.round(4)})

# ---------------- 4. Clientes fijos para la demo ----------------
DEMO = {
  # id: (producto, edad, antig, mes, canal, cronico, chequeo, atenc, seg, quintil_objetivo)
  "105823": ("CANN", 34, 4, "M8", "CORREDORES", False, False, 1, 1, "Q5"),  # elegible
  "208411": ("CANN", 63, 6, "M8", "CORREDORES", True,  False, 11, 3, "Q4"), # crónico -> no preventivo
  "310577": ("CANN", 41, 3, "M8", "ALIANZAS",  False, True,  2, 1, "Q5"),   # ya hizo chequeo
  "412900": ("CANC", 50, 9, "M8", "CORREDORES", False, False, 3, 2, "Q1"),  # riesgo bajo
}
for cid in DEMO:
    for df in (clientes, segmentos, scores):
        df.drop(df[df.id_cliente == cid].index, inplace=True)

def cortes(prod):
    p = scores.loc[scores.producto == prod, "prob_fuga"]
    return p.quantile([0, .2, .4, .6, .8, 1]).values

rows_c, rows_s, rows_sc = [], [], []
for cid, (prod, ed, an, me, ca, cr, ch, at, sg, q) in DEMO.items():
    c = cortes(prod); k = int(q[1]) - 1
    p_demo = round((c[k] + c[k + 1]) / 2, 4)
    pr = round((900 if prod == "CANN" else 1500) * (1 + (ed - 18) / 60), 2)
    rows_c.append(dict(id_cliente=cid, producto=prod, edad=ed, antiguedad_anios=an, mes_vigencia=me,
        canal_general=ca, prima_anual_soles=pr, condicion_cronica=cr, chequeo_preventivo_anio=ch,
        n_atenciones_12m=at, monto_siniestros_12m=round(at * 350.0, 2), estado_poliza="ACTIVA",
        email_ficticio=f"cliente{cid}@example.com"))
    rows_s.append(dict(id_cliente=cid, id_segmento=sg))
    rows_sc.append(dict(id_cliente=cid, producto=prod, prob_fuga=p_demo))
clientes = pd.concat([clientes, pd.DataFrame(rows_c)], ignore_index=True)
segmentos = pd.concat([segmentos, pd.DataFrame(rows_s)], ignore_index=True)
scores = pd.concat([scores, pd.DataFrame(rows_sc)], ignore_index=True)

scores["quintil"] = scores.groupby("producto")["prob_fuga"].transform(
    lambda s: pd.qcut(s.rank(method="first"), 5, labels=["Q1", "Q2", "Q3", "Q4", "Q5"]).astype(str))
scores["nivel_riesgo"] = scores.quintil.map({"Q1": "Bajo", "Q2": "Bajo", "Q3": "Medio", "Q4": "Alto", "Q5": "Alto"})
scores["fecha_score"] = FECHA_SCORE
scores = scores.drop(columns="producto")

enlaces = pd.DataFrame([{"tipo": "chequeo_preventivo_anual",
    "url": "https://example.com/agenda-chequeo-preventivo", "vigente": True}])

clientes.to_csv(OUT / "clientes.csv", index=False)
cat_seg.to_csv(OUT / "cat_segmentos.csv", index=False)
segmentos.to_csv(OUT / "segmentos.csv", index=False)
scores.to_csv(OUT / "scores_fuga.csv", index=False)
enlaces.to_csv(OUT / "enlaces.csv", index=False)
print("Dataset generado en", OUT.resolve())
