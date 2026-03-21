# =========================================================
# IMPORTACIONES
# =========================================================
import os
import re
import logging
from io import BytesIO

import pandas as pd
from dotenv import load_dotenv
from psycopg_pool import ConnectionPool

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware


# =========================================================
# CONFIG
# =========================================================
load_dotenv()

def require_env(name: str):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Falta variable de entorno: {name}")
    return value

DB_USER = require_env("DB_USER")
DB_PASSWORD = require_env("DB_PASSWORD")
DB_HOST = require_env("DB_HOST")
DB_PORT = require_env("DB_PORT")
DB_NAME = require_env("DB_NAME")

DATABASE_URL = f"""
dbname={DB_NAME}
user={DB_USER}
password={DB_PASSWORD}
host={DB_HOST}
port={DB_PORT}
"""

# =========================================================
# LOGGING
# =========================================================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("curso_service")


# =========================================================
# DB POOL
# =========================================================
pool = ConnectionPool(
    conninfo=DATABASE_URL,
    min_size=3,
    max_size=10
)

def get_conn():
    return pool.connection()


# =========================================================
# APP
# =========================================================
app = FastAPI(title="Curso Microservice")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# CONSTANTES
# =========================================================
EXPECTED_COLUMNS = [
    'gdo','apellidos_nombres','cc','curso','ano','fecha'
]


# =========================================================
# NORMALIZADOR
# =========================================================
def normalize_column(name: str) -> str:
    cleaned = name.lower().strip()
    cleaned = re.sub(r'[\s\.\-]+', '_', cleaned)
    cleaned = re.sub(r'[^a-z0-9_]', '', cleaned)

    mapping = {
        "gdo": "gdo",
        "apellidosynombres": "apellidos_nombres",
        "cc": "cc",
        "curso": "curso",
        "ano": "ano",
        "fecha": "fecha"
    }

    return mapping.get(cleaned, cleaned)


# =========================================================
# PROCESAMIENTO
# =========================================================
def procesar_archivo(file_bytes: bytes, filename: str) -> int:

    if filename.endswith(".csv"):
        df = pd.read_csv(BytesIO(file_bytes), header=None)
    else:
        df = pd.read_excel(BytesIO(file_bytes), header=None)

    if df.empty:
        raise HTTPException(status_code=400, detail="Archivo vacío")

    registros = []

    for i in range(1, len(df)):  # saltar encabezado

        try:
            row = df.iloc[i]

            # 🔹 MAPEO EXACTO SEGÚN TU EXCEL
            gdo = str(row[0]).strip() if len(row) > 0 else ''
            nombre = str(row[1]).strip() if len(row) > 1 else ''
            cc = str(row[2]).strip() if len(row) > 2 else ''
            curso = str(row[3]).strip() if len(row) > 3 else ''
            ano_raw = row[4] if len(row) > 4 else None
            fecha_raw = row[5] if len(row) > 5 else None

            # 🔹 VALIDACIÓN
            if not cc or not curso:
                continue

            # 🔹 AÑO SEGURO
            try:
                anio = int(float(ano_raw)) if ano_raw not in (None, '') else None
            except:
                anio = None

            # 🔹 FECHA SEGURA
            fecha = None
            if fecha_raw not in (None, ''):
                fecha = pd.to_datetime(fecha_raw, errors="coerce")
                if pd.isna(fecha):
                    fecha = None
                else:
                    fecha = fecha.date()

            registros.append((
                gdo,
                nombre,
                cc,
                curso,
                anio,
                fecha
            ))

        except Exception as e:
            logger.warning(f"Error fila {i+1}: {e}")
            continue

    if not registros:
        raise HTTPException(status_code=400, detail="No hay registros válidos")

    # 🔥 INSERT MASIVO CORRECTO
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:

                cur.executemany("""
                    INSERT INTO curso_realizados
                    (grd, nombre, cedula, curso, anio, fecha)
                    VALUES (%s,%s,%s,%s,%s,%s)
                """, registros)

            conn.commit()

    except Exception:
        logger.exception("Error insertando en BD")
        raise HTTPException(status_code=500, detail="Error base de datos")

    return len(registros)
# =========================================================
# ENDPOINTS
# =========================================================

# 🔹 1. SUBIR ARCHIVO
@app.post("/api/cursos/upload")
async def upload_cursos(file: UploadFile = File(...)):

    try:
        content = await file.read()
        total = procesar_archivo(content, file.filename)

        return {
            "status": "ok",
            "insertados": total
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Error procesando archivo")
        raise HTTPException(
            status_code=500,
            detail="Error interno"
        )

# =========================================================
# ESTADISTICAS CURSOS
# =========================================================
# =========================================================
# ESTADISTICAS CURSOS
# =========================================================
@app.get("/api/cursos/estadisticas")
def estadisticas_cursos():

    OFICIALES = {"BG","CR","CT","GR","MG","MY","ST","TC","TE"}
    SUBOFICIALES = {"C3","CP","CS","SM","SMC","SMCC","SP","SS","SV"}
    SOLDADOS = {"SLP","SL8","SL12","SLR"}

    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT grd, curso, anio
                    FROM curso_realizados
                """)
                rows = cur.fetchall()
    except Exception:
        logger.exception("Error consultando estadisticas")
        raise HTTPException(500, "Error base de datos")

    # ================= BASE =================
    por_curso = {}
    por_anio = {}
    por_grado = {}

    clasificacion = {
        "oficiales": 0,
        "suboficiales": 0,
        "soldados": 0,
        "civiles": 0
    }

    por_curso_clasificacion = {}
    por_anio_clasificacion = {}
    por_anio_curso = {}

    # 🔥 NIVEL PRO
    por_anio_curso_clasificacion = {}
    por_anio_curso_grado = {}   # 🔥 NUEVO

    # =====================================================
    for grd, curso, anio in rows:

        grd = (grd or "").strip().upper()
        curso = (curso or "").strip()
        anio = str(anio or 0)

        # 🔹 CLASIFICACIÓN
        if grd in OFICIALES:
            tipo = "oficiales"
        elif grd in SUBOFICIALES:
            tipo = "suboficiales"
        elif grd in SOLDADOS:
            tipo = "soldados"
        else:
            tipo = "civiles"

        # ================= BASICOS =================
        por_curso[curso] = por_curso.get(curso, 0) + 1
        por_anio[anio] = por_anio.get(anio, 0) + 1
        por_grado[grd] = por_grado.get(grd, 0) + 1
        clasificacion[tipo] += 1

        # ================= CURSO vs CLASIFICACION =================
        if curso not in por_curso_clasificacion:
            por_curso_clasificacion[curso] = {
                "oficiales": 0,
                "suboficiales": 0,
                "soldados": 0,
                "civiles": 0
            }
        por_curso_clasificacion[curso][tipo] += 1

        # ================= AÑO vs CLASIFICACION =================
        if anio not in por_anio_clasificacion:
            por_anio_clasificacion[anio] = {
                "oficiales": 0,
                "suboficiales": 0,
                "soldados": 0,
                "civiles": 0
            }
        por_anio_clasificacion[anio][tipo] += 1

        # ================= AÑO vs CURSO =================
        if anio not in por_anio_curso:
            por_anio_curso[anio] = {}
        por_anio_curso[anio][curso] = por_anio_curso[anio].get(curso, 0) + 1

        # ================= 🔥 AÑO + CURSO + CLASIFICACION =================
        if anio not in por_anio_curso_clasificacion:
            por_anio_curso_clasificacion[anio] = {}

        if curso not in por_anio_curso_clasificacion[anio]:
            por_anio_curso_clasificacion[anio][curso] = {
                "oficiales": 0,
                "suboficiales": 0,
                "soldados": 0,
                "civiles": 0
            }

        por_anio_curso_clasificacion[anio][curso][tipo] += 1

        # ================= 🔥 NUEVO: AÑO + CURSO + GRADO =================
        if anio not in por_anio_curso_grado:
            por_anio_curso_grado[anio] = {}

        if curso not in por_anio_curso_grado[anio]:
            por_anio_curso_grado[anio][curso] = {}

        por_anio_curso_grado[anio][curso][grd] = \
            por_anio_curso_grado[anio][curso].get(grd, 0) + 1

    # =====================================================
    return {
        "total_registros": len(rows),

        "por_curso": por_curso,
        "por_anio": por_anio,
        "por_grado": por_grado,
        "clasificacion": clasificacion,

        "por_curso_clasificacion": por_curso_clasificacion,
        "por_anio_clasificacion": por_anio_clasificacion,
        "por_anio_curso": por_anio_curso,

        # 🔥 NIVEL PRO
        "por_anio_curso_clasificacion": por_anio_curso_clasificacion,
        "por_anio_curso_grado": por_anio_curso_grado
    }
# 🔹 2. HEALTHCHECK
@app.get("/health")
def health():
    return {"status": "ok"}


# =========================================================
# SHUTDOWN
# =========================================================
@app.on_event("shutdown")
def shutdown():
    pool.close()