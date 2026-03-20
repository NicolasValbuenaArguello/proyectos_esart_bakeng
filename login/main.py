# ==========================================================
# IMPORTACIONES
# ==========================================================

import logging
import os
import threading
import time

import psycopg

from psycopg_pool import ConnectionPool

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from passlib.context import CryptContext
from dotenv import load_dotenv

from auth.jwt_manager import crear_token


# ==========================================================
# HASH PASSWORD
# ==========================================================

pwd_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto"
)

DUMMY_PASSWORD_HASH = "$argon2id$v=19$m=65536,t=3,p=4$6d3bu1eKMYaw1rqX0vqf3w$4Zro6XnLr4A9dQGq0/yrZhJL3JNKxVJz1tcHTul3e8s"

MAX_LOGIN_ATTEMPTS = 5
ATTEMPT_WINDOW_SECONDS = 300
LOCKOUT_SECONDS = 900

login_attempts = {}
attempts_lock = threading.Lock()

logger = logging.getLogger(__name__)


# ==========================================================
# VARIABLES DE ENTORNO
# ==========================================================

load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")


def require_env(name: str, value: str | None) -> str:
    if value:
        return value

    raise RuntimeError(f"Falta la variable de entorno requerida: {name}")


DB_USER = require_env("DB_USER", DB_USER)
DB_PASSWORD = require_env("DB_PASSWORD", DB_PASSWORD)
DB_HOST = require_env("DB_HOST", DB_HOST)
DB_PORT = require_env("DB_PORT", DB_PORT)
DB_NAME = require_env("DB_NAME", DB_NAME)


# ==========================================================
# CONEXION POSTGRES
# ==========================================================

DATABASE_URL = f"""
dbname={DB_NAME}
user={DB_USER}
password={DB_PASSWORD}
host={DB_HOST}
port={DB_PORT}
"""


# ==========================================================
# POOL DE CONEXIONES
# ==========================================================

pool = ConnectionPool(
    conninfo=DATABASE_URL,
    min_size=2,
    max_size=20
)


def normalize_usuario(usuario: str) -> str:
    return usuario.strip()


def build_attempt_key(usuario: str, client_ip: str) -> str:
    return f"{client_ip}:{usuario.casefold()}"


def get_client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()

    return request.client.host if request.client else "desconocido"


def get_attempt_state(key: str) -> dict:
    now = time.time()

    with attempts_lock:
        state = login_attempts.get(key)

        if not state:
            return {"count": 0, "first_attempt": now, "locked_until": 0.0}

        if state["locked_until"] > now:
            return state.copy()

        if now - state["first_attempt"] > ATTEMPT_WINDOW_SECONDS:
            login_attempts.pop(key, None)
            return {"count": 0, "first_attempt": now, "locked_until": 0.0}

        return state.copy()


def register_failed_attempt(key: str) -> None:
    now = time.time()

    with attempts_lock:
        state = login_attempts.get(key)

        if not state or now - state["first_attempt"] > ATTEMPT_WINDOW_SECONDS:
            login_attempts[key] = {
                "count": 1,
                "first_attempt": now,
                "locked_until": 0.0
            }
            return

        state["count"] += 1
        if state["count"] >= MAX_LOGIN_ATTEMPTS:
            state["locked_until"] = now + LOCKOUT_SECONDS


def clear_failed_attempts(key: str) -> None:
    with attempts_lock:
        login_attempts.pop(key, None)


def raise_invalid_credentials(key: str) -> None:
    register_failed_attempt(key)
    raise HTTPException(
        status_code=401,
        detail="Credenciales inválidas"
    )


# ==========================================================
# FASTAPI
# ==========================================================

app = FastAPI()


@app.on_event("shutdown")
def shutdown():
    pool.close()


# ==========================================================
# CORS
# ==========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================================
# LOGIN
# ==========================================================

@app.post("/api/login")
async def login(
    request: Request,
    usuario: str = Form(...),
    password: str = Form(...)
):

    try:
        usuario = normalize_usuario(usuario)
        password = password or ""

        if not usuario or not password:
            raise HTTPException(
                status_code=400,
                detail="Usuario y password son requeridos"
            )

        if len(usuario) > 150 or len(password) > 1024:
            raise HTTPException(
                status_code=400,
                detail="Credenciales con formato inválido"
            )

        client_ip = get_client_ip(request)
        attempt_key = build_attempt_key(usuario, client_ip)
        attempt_state = get_attempt_state(attempt_key)

        if attempt_state["locked_until"] > time.time():
            raise HTTPException(
                status_code=429,
                detail="Demasiados intentos. Intenta de nuevo más tarde"
            )

        with pool.connection() as conn:

            with conn.cursor() as cur:

                # ==================================================
                # OBTENER USUARIO
                # ==================================================

                cur.execute("""
                    SELECT id, usuario, password_hash
                    FROM usuarios
                    WHERE usuario = %s
                    AND activo = TRUE
                """,(usuario,))

                user = cur.fetchone()

                if not user:
                    pwd_context.verify(password, DUMMY_PASSWORD_HASH)
                    raise_invalid_credentials(attempt_key)

                user_id = user[0]
                user_usuario = user[1]
                user_password = user[2]


                # ==================================================
                # VALIDAR PASSWORD
                # ==================================================

                if not pwd_context.verify(password, user_password):
                    raise_invalid_credentials(attempt_key)

                if pwd_context.needs_update(user_password):
                    new_hash = pwd_context.hash(password)
                    cur.execute("""
                        UPDATE usuarios
                        SET password_hash = %s
                        WHERE id = %s
                    """, (new_hash, user_id))


                # ==================================================
                # OBTENER ROL
                # ==================================================

                cur.execute("""
                    SELECT r.nombre, r.id
                    FROM usuario_rol ur
                    JOIN roles r ON r.id = ur.rol_id
                    WHERE ur.usuario_id = %s
                """,(user_id,))

                rol = cur.fetchone()

                rol_usuario = rol[0] if rol else "USUARIO"
                rol_id = rol[1] if rol else None


                # ==================================================
                # OBTENER PAGINAS (ROL + OVERRIDE USUARIO)
                # ==================================================

                cur.execute("""

                SELECT

                p.ruta,

                CASE
                    WHEN up.tiene_permiso IS NOT NULL
                    THEN up.tiene_permiso
                    ELSE rp.tiene_permiso
                END as permiso,

                CASE
                    WHEN up.puede_ver IS NOT NULL
                    THEN up.puede_ver
                    ELSE rp.puede_ver
                END as ver,

                CASE
                    WHEN up.puede_crear IS NOT NULL
                    THEN up.puede_crear
                    ELSE rp.puede_crear
                END as crear,

                CASE
                    WHEN up.puede_editar IS NOT NULL
                    THEN up.puede_editar
                    ELSE rp.puede_editar
                END as editar,

                CASE
                    WHEN up.puede_eliminar IS NOT NULL
                    THEN up.puede_eliminar
                    ELSE rp.puede_eliminar
                END as eliminar

                FROM paginas p

                LEFT JOIN rol_pagina rp
                ON rp.pagina_id = p.id
                AND rp.rol_id = %s

                LEFT JOIN usuario_pagina up
                ON up.usuario_id = %s
                AND up.pagina_id = p.id

                """,(rol_id,user_id))


                paginas = []

                for row in cur.fetchall():
                    paginas.append({
                        "ruta": row[0],
                        "permiso": row[1],
                        "ver": row[2],
                        "crear": row[3],
                        "editar": row[4],
                        "eliminar": row[5]
                    })


                # ==================================================
                # CREAR TOKEN
                # ==================================================

                token = crear_token({

                    "sub": user_usuario,
                    "user_id": user_id,
                    "rol": rol_usuario

                })


                # ==================================================
                # RESPUESTA
                # ==================================================

                response = {

                    "access_token": token,
                    "token_type": "bearer",
                    "usuario": user_usuario,
                    "rol": rol_usuario,
                    "paginas": paginas

                }

                clear_failed_attempts(attempt_key)
                conn.commit()

                return response


    except HTTPException:
        raise
    except psycopg.Error:
        logger.exception("Error de base de datos en /api/login")
        raise HTTPException(
            status_code=500,
            detail="Error interno del servidor"
        )
    except Exception:
        logger.exception("Error no controlado en /api/login")

        raise HTTPException(
            status_code=500,
            detail="Error interno del servidor"
        )
