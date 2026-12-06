# Diccionario de datos (dataset 100% sintético)

## clientes.csv — 1 fila por asegurado
| Columna | Descripción |
|---|---|
| id_cliente | Identificador de 6 dígitos (leer como texto) |
| producto | CANN / CANC |
| edad, antiguedad_anios | Edad y años como asegurado |
| mes_vigencia | M1–M12; M8 = ventana de intervención |
| canal_general | CORREDORES, ALIANZAS, DIGITAL, FUERZA DE VENTAS |
| prima_anual_soles | Prima anual simulada |
| condicion_cronica | Dato sensible: solo lo usa la regla de elegibilidad |
| chequeo_preventivo_anio | Ya realizó su chequeo preventivo este año |
| n_atenciones_12m, monto_siniestros_12m | Uso de la póliza en 12 meses |
| estado_poliza | ACTIVA |
| email_ficticio | Correo de prueba (@example.com) |

## cat_segmentos.csv / segmentos.csv
Catálogo de 5 segmentos y asignación por cliente (simula K-Prototypes).

## scores_fuga.csv
prob_fuga (simula el modelo ML), quintil por producto (Q5 = mayor riesgo), nivel_riesgo (Bajo Q1–Q2, Medio Q3, Alto Q4–Q5), fecha_score.

## enlaces.csv
Enlace ficticio para agendar el chequeo preventivo anual.

## Regla de elegibilidad
Póliza ACTIVA y M8 y sin condición crónica y sin chequeo en el año y quintil Q4 o Q5.

## Clientes de demo
| ID | Escenario | Resultado esperado |
|---|---|---|
| 105823 | CANN, M8, no crónico, sin chequeo, Q5 | Elegible → ofrece invitación |
| 208411 | CANN, M8, crónico, Q4 | No elegible → continuidad de cuidado |
| 310577 | Q5, ya hizo chequeo | No elegible → contacto de valor |
| 412900 | CANC, Q1 | Sin intervención prioritaria |
| 999999 | No existe | No inventa datos |
