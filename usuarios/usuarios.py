# =========================================================
# IMPORTACIONES
# =========================================================

import json
import logging
import os
import re

import psycopg
from psycopg_pool import ConnectionPool

from fastapi import FastAPI, APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from json import JSONDecodeError
from passlib.context import CryptContext
from dotenv import load_dotenv

from auth.dependencies import verificar_token


# =========================================================
# VARIABLES ENTORNO
# =========================================================

load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

logger = logging.getLogger(__name__)

MAX_TEXT_LENGTH = 150
MAX_EMAIL_LENGTH = 254
MAX_PASSWORD_LENGTH = 1024
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# =========================================================
# CONEXION POSTGRES
# =========================================================

def require_env(name: str, value: str | None) -> str:
    if value:
        return value

    raise RuntimeError(f"Falta la variable de entorno requerida: {name}")


DB_USER = require_env("DB_USER", DB_USER)
DB_PASSWORD = require_env("DB_PASSWORD", DB_PASSWORD)
DB_HOST = require_env("DB_HOST", DB_HOST)
DB_PORT = require_env("DB_PORT", DB_PORT)
DB_NAME = require_env("DB_NAME", DB_NAME)


DATABASE_URL = f"""
dbname={DB_NAME}
user={DB_USER}
password={DB_PASSWORD}
host={DB_HOST}
port={DB_PORT}
"""

pool = ConnectionPool(
    conninfo=DATABASE_URL,
    min_size=5,
    max_size=20
)


def get_conn():
    return pool.connection()


# =========================================================
# HASH PASSWORD
# =========================================================

pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto"
)


# =========================================================
# APP
# =========================================================

app = FastAPI()
router = APIRouter()


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# CARPETA FOTOS
# =========================================================

UPLOAD_DIR = "uploads/usuarios"
os.makedirs(UPLOAD_DIR, exist_ok=True)
UPLOAD_DIR_ABS = os.path.abspath(UPLOAD_DIR)


def require_super(payload: dict) -> None:
    if payload.get("rol") != "SUPER":
        raise HTTPException(status_code=403, detail="No autorizado")


def get_user_page_permission(user_id: int, page_route: str) -> dict | None:
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        COALESCE(up.tiene_permiso, rp.tiene_permiso, FALSE) AS tiene_permiso,
                        COALESCE(up.puede_ver, rp.puede_ver, FALSE) AS puede_ver,
                        COALESCE(up.puede_crear, rp.puede_crear, FALSE) AS puede_crear,
                        COALESCE(up.puede_editar, rp.puede_editar, FALSE) AS puede_editar,
                        COALESCE(up.puede_eliminar, rp.puede_eliminar, FALSE) AS puede_eliminar
                    FROM paginas p
                    LEFT JOIN usuario_pagina up
                        ON up.pagina_id = p.id
                        AND up.usuario_id = %s
                    LEFT JOIN usuario_rol ur
                        ON ur.usuario_id = %s
                    LEFT JOIN rol_pagina rp
                        ON rp.pagina_id = p.id
                        AND rp.rol_id = ur.rol_id
                    WHERE p.ruta = %s
                """, (user_id, user_id, page_route))

                row = cur.fetchone()
    except psycopg.Error:
        logger.exception("Error consultando permisos de usuario para %s", page_route)
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    if not row:
        return None

    return {
        "tiene_permiso": row[0],
        "ver": row[1],
        "crear": row[2],
        "editar": row[3],
        "eliminar": row[4]
    }


def require_user_access(payload: dict, page_route: str, action: str) -> None:
    if payload.get("rol") == "SUPER":
        return

    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=403, detail="No autorizado")

    permissions = get_user_page_permission(user_id, page_route)
    if not permissions or not permissions.get("tiene_permiso") or not permissions.get(action):
        raise HTTPException(status_code=403, detail="No autorizado")


def normalize_text(value: str, field_name: str, max_length: int = MAX_TEXT_LENGTH) -> str:
    normalized = (value or "").strip()

    if not normalized:
        raise HTTPException(status_code=400, detail=f"{field_name} es requerido")

    if len(normalized) > max_length:
        raise HTTPException(status_code=400, detail=f"{field_name} excede la longitud permitida")

    return normalized


def normalize_optional_password(password: str | None) -> str | None:
    if password is None:
        return None

    normalized = password.strip()

    if not normalized:
        return None

    if len(normalized) > MAX_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail="Password excede la longitud permitida")

    return normalized


def normalize_email(correo: str) -> str:
    normalized = normalize_text(correo, "correo", MAX_EMAIL_LENGTH).lower()

    if not EMAIL_REGEX.match(normalized):
        raise HTTPException(status_code=400, detail="Correo inválido")

    return normalized


def parse_permisos(permisos_raw: str) -> list[dict]:
    try:
        permisos = json.loads(permisos_raw)
    except JSONDecodeError:
        raise HTTPException(status_code=400, detail="Permisos inválidos")

    if not isinstance(permisos, list):
        raise HTTPException(status_code=400, detail="Permisos inválidos")

    permisos_normalizados = []

    for permiso in permisos:
        if not isinstance(permiso, dict) or "id" not in permiso:
            raise HTTPException(status_code=400, detail="Permisos inválidos")

        try:
            pagina_id = int(permiso["id"])
        except (TypeError, ValueError):
            raise HTTPException(status_code=400, detail="Permisos inválidos")

        permisos_normalizados.append({
            "id": pagina_id,
            "tiene_permiso": bool(permiso.get("tiene_permiso", False)),
            "ver": bool(permiso.get("ver", False)),
            "crear": bool(permiso.get("crear", False)),
            "editar": bool(permiso.get("editar", False)),
            "eliminar": bool(permiso.get("eliminar", False))
        })

    return permisos_normalizados


def get_photo_path(entity_id: int, original_filename: str | None) -> str:
    if not original_filename:
        raise HTTPException(status_code=400, detail="Archivo inválido")

    _, ext = os.path.splitext(original_filename)
    ext = ext.lower()

    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Formato de imagen no permitido")

    return os.path.join(UPLOAD_DIR, f"{entity_id}{ext}")


def save_photo(upload: UploadFile, entity_id: int) -> str:
    destination = get_photo_path(entity_id, upload.filename)
    destination_abs = os.path.abspath(destination)

    if os.path.commonpath([UPLOAD_DIR_ABS, destination_abs]) != UPLOAD_DIR_ABS:
        raise HTTPException(status_code=400, detail="Ruta de archivo inválida")

    bytes_written = 0

    try:
        upload.file.seek(0)
        with open(destination_abs, "wb") as buffer:
            while True:
                chunk = upload.file.read(1024 * 1024)
                if not chunk:
                    break

                bytes_written += len(chunk)
                if bytes_written > MAX_IMAGE_SIZE_BYTES:
                    raise HTTPException(status_code=400, detail="La imagen excede el tamaño permitido")

                buffer.write(chunk)
    finally:
        upload.file.close()

    return destination.replace("\\", "/")


def safe_remove_photo(photo_path: str | None) -> None:
    if not photo_path:
        return

    absolute_path = os.path.abspath(photo_path)

    if os.path.commonpath([UPLOAD_DIR_ABS, absolute_path]) != UPLOAD_DIR_ABS:
        logger.warning("Se bloqueó intento de borrar archivo fuera del directorio de uploads: %s", photo_path)
        return

    if os.path.exists(absolute_path):
        os.remove(absolute_path)


def ensure_unique_user_fields(cur, usuario: str, correo: str, exclude_user_id: int | None = None) -> None:
    params = [usuario, correo]
    query = """
        SELECT usuario, correo
        FROM usuarios
        WHERE (usuario = %s OR correo = %s)
    """

    if exclude_user_id is not None:
        query += " AND id <> %s"
        params.append(exclude_user_id)

    cur.execute(query, tuple(params))

    for existing_usuario, existing_correo in cur.fetchall():
        if existing_usuario == usuario:
            raise HTTPException(status_code=409, detail="El usuario ya existe")
        if existing_correo == correo:
            raise HTTPException(status_code=409, detail="El correo ya existe")


# =========================================================
# CREAR USUARIO
# =========================================================
@router.post("/api/usuarios")
async def crear_usuario(

    payload: dict = Depends(verificar_token),

    nombre_completo: str = Form(...),
    correo: str = Form(...),
    usuario: str = Form(...),
    password: str = Form(...),

    grado_id: int = Form(...),
    division_id: int = Form(...),
    brigada_id: int = Form(...),
    batallon_id: int = Form(...),

    rol_id: int = Form(...),
    permisos: str = Form(...),

    foto: UploadFile = File(None)
):

    require_user_access(payload, "/usuarios/nuevos", "crear")

    nombre_completo = normalize_text(nombre_completo, "nombre_completo")
    correo = normalize_email(correo)
    usuario = normalize_text(usuario, "usuario")
    password = normalize_optional_password(password)
    permisos = parse_permisos(permisos)

    if not password:
        raise HTTPException(status_code=400, detail="Password es requerido")

    password_hash = pwd_context.hash(password)
    foto_ruta = None

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                ensure_unique_user_fields(cur, usuario, correo)

                cur.execute("""
                INSERT INTO usuarios
                (
                    nombre_completo,
                    correo,
                    usuario,
                    password_hash,
                    grado_id,
                    division_id,
                    brigada_id,
                    batallon_id
                )
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                RETURNING id
                """,(
                    nombre_completo,
                    correo,
                    usuario,
                    password_hash,
                    grado_id,
                    division_id,
                    brigada_id,
                    batallon_id
                ))

                usuario_id = cur.fetchone()[0]

                if foto:
                    foto_ruta = save_photo(foto, usuario_id)
                    cur.execute("""
                    UPDATE usuarios
                    SET foto=%s
                    WHERE id=%s
                    """,(foto_ruta,usuario_id))

                cur.execute("""
                INSERT INTO usuario_rol(usuario_id,rol_id)
                VALUES (%s,%s)
                """,(usuario_id,rol_id))

                for p in permisos:

                    cur.execute("""
                    INSERT INTO usuario_pagina
                    (
                        usuario_id,
                        pagina_id,
                        tiene_permiso,
                        puede_ver,
                        puede_crear,
                        puede_editar,
                        puede_eliminar
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                    """,(
                        usuario_id,
                        p["id"],
                        p["tiene_permiso"],
                        p["ver"],
                        p["crear"],
                        p["editar"],
                        p["eliminar"]
                    ))

            conn.commit()
    except HTTPException:
        if foto_ruta:
            safe_remove_photo(foto_ruta)
        raise
    except psycopg.Error:
        if foto_ruta:
            safe_remove_photo(foto_ruta)
        logger.exception("Error de base de datos creando usuario")
        raise HTTPException(status_code=500, detail="Error interno del servidor")
    except Exception:
        if foto_ruta:
            safe_remove_photo(foto_ruta)
        logger.exception("Error no controlado creando usuario")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    return {"mensaje":"usuario creado"}


# =========================================================
# LISTAR USUARIOS
# =========================================================

@router.get("/api/usuarios")
async def usuarios(payload: dict = Depends(verificar_token)):
    require_user_access(payload, "/usuarios/listado", "ver")

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                SELECT
                    u.id,
                    u.nombre_completo,
                    u.usuario,
                    u.correo,
                    u.foto,
                    g.nombre,
                    d.codigo
                FROM usuarios u
                LEFT JOIN grados g ON g.id = u.grado_id
                LEFT JOIN divisiones d ON d.id = u.division_id
                """)

                rows = cur.fetchall()
    except psycopg.Error:
        logger.exception("Error de base de datos listando usuarios")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    return [
        {
            "id":r[0],
            "nombre":r[1],
            "usuario":r[2],
            "correo":r[3],
            "foto":r[4],
            "grado":r[5],
            "division":r[6]
        }
        for r in rows
    ]


# =========================================================
# USUARIOS + PERMISOS
# =========================================================
@router.get("/api/usuarios/permisos")
async def usuarios_permisos(payload: dict = Depends(verificar_token)):
    require_user_access(payload, "/usuarios/listado", "ver")

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        u.id,
                        u.nombre_completo,
                        u.usuario,
                        u.correo,
                        u.foto,

                        u.grado_id,
                        u.division_id,
                        u.brigada_id,
                        u.batallon_id,

                        g.nombre,
                        d.codigo,

                        r.id,
                        r.nombre,

                        p.nombre,

                        up.tiene_permiso,
                        up.puede_ver,
                        up.puede_crear,
                        up.puede_editar,
                        up.puede_eliminar

                    FROM usuarios u

                    LEFT JOIN grados g
                    ON g.id = u.grado_id

                    LEFT JOIN divisiones d
                    ON d.id = u.division_id

                    LEFT JOIN usuario_rol ur
                    ON ur.usuario_id = u.id

                    LEFT JOIN roles r
                    ON r.id = ur.rol_id

                    LEFT JOIN usuario_pagina up
                    ON up.usuario_id = u.id

                    LEFT JOIN paginas p
                    ON p.id = up.pagina_id

                    ORDER BY u.id
                """)

                rows = cur.fetchall()
    except psycopg.Error:
        logger.exception("Error de base de datos listando usuarios con permisos")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    usuarios = {}

    for r in rows:

        uid = r[0]

        if uid not in usuarios:

            usuarios[uid] = {

                "id": r[0],
                "nombre": r[1],
                "usuario": r[2],
                "correo": r[3],
                "foto": r[4],

                "grado_id": r[5],
                "division_id": r[6],
                "brigada_id": r[7],
                "batallon_id": r[8],

                "grado": r[9],
                "division": r[10],

                "rol_id": r[11],
                "rol": r[12],

                "permisos": []
            }

        # PAGINAS / PERMISOS
        if r[13]:

            usuarios[uid]["permisos"].append({

                "pagina": r[13],
                "tiene_permiso": r[14],
                "ver": r[15],
                "crear": r[16],
                "editar": r[17],
                "eliminar": r[18]

            })

    return list(usuarios.values())


# =========================================================
# GRADOS
# =========================================================

@router.get("/api/grados")
async def grados():

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("SELECT id,nombre FROM grados ORDER BY nivel")

                rows = cur.fetchall()
    except psycopg.Error:
        logger.exception("Error de base de datos consultando grados")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    return [{"id":r[0],"nombre":r[1]} for r in rows]


# =========================================================
# ROLES
# =========================================================

@router.get("/api/roles")
async def roles():

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("SELECT id,nombre FROM roles")

                rows = cur.fetchall()
    except psycopg.Error:
        logger.exception("Error de base de datos consultando roles")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    return [{"id":r[0],"nombre":r[1]} for r in rows]


# =========================================================
# PAGINAS
# =========================================================

@router.get("/api/paginas")
async def paginas():

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                SELECT id,nombre,ruta
                FROM paginas
                WHERE activa=TRUE
                """)

                rows = cur.fetchall()
    except psycopg.Error:
        logger.exception("Error de base de datos consultando paginas")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    return [{"id":r[0],"nombre":r[1],"ruta":r[2]} for r in rows]


# =========================================================
# DIVISIONES
# =========================================================

@router.get("/api/divisiones")
async def divisiones():

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("SELECT id,codigo FROM divisiones")

                rows = cur.fetchall()
    except psycopg.Error:
        logger.exception("Error de base de datos consultando divisiones")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    return [{"id":r[0],"codigo":r[1]} for r in rows]


# =========================================================
# BRIGADAS
# =========================================================

@router.get("/api/brigadas/{division_id}")
async def brigadas(division_id:int):

    try:

        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                SELECT id,codigo
                FROM brigadas
                WHERE division_id=%s
                """,(division_id,))

                rows = cur.fetchall()

        return [{"id":r[0],"codigo":r[1]} for r in rows]

    except psycopg.Error:

        logger.exception("Error de base de datos consultando brigadas")
        raise HTTPException(
            status_code=500,
            detail="Error interno del servidor"
        )

# =========================================================
# BATALLONES
# =========================================================

@router.get("/api/batallones/{brigada_id}")
async def batallones(brigada_id:int):

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                SELECT id,codigo
                FROM batallones
                WHERE brigada_id=%s
                """,(brigada_id,))

                rows = cur.fetchall()
    except psycopg.Error:
        logger.exception("Error de base de datos consultando batallones")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    return [{"id":r[0],"codigo":r[1]} for r in rows]

# =========================================================
# ELIMINAR USUARIO
# =========================================================

@router.delete("/api/usuarios/{usuario_id}")
async def eliminar_usuario(
    usuario_id: int,
    payload: dict = Depends(verificar_token)
):

    require_user_access(payload, "/usuarios/listado", "eliminar")

    if payload.get("user_id") == usuario_id:
        raise HTTPException(status_code=400, detail="No puedes eliminar tu propio usuario")

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                SELECT foto
                FROM usuarios
                WHERE id=%s
                """,(usuario_id,))

                row = cur.fetchone()

                if not row:
                    raise HTTPException(status_code=404, detail="Usuario no existe")

                foto = row[0]

                cur.execute("""
                DELETE FROM usuario_pagina
                WHERE usuario_id=%s
                """,(usuario_id,))

                cur.execute("""
                DELETE FROM usuario_rol
                WHERE usuario_id=%s
                """,(usuario_id,))

                cur.execute("""
                DELETE FROM usuarios
                WHERE id=%s
                """,(usuario_id,))

            conn.commit()
    except HTTPException:
        raise
    except psycopg.Error:
        logger.exception("Error de base de datos eliminando usuario")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    safe_remove_photo(foto)

    return {"mensaje":"usuario eliminado"}

# =========================================================
# ACTUALIZAR USUARIO
# =========================================================
@router.put("/api/usuarios/{usuario_id}")
async def actualizar_usuario(

    usuario_id:int,
    payload: dict = Depends(verificar_token),

    nombre_completo: str = Form(...),
    correo: str = Form(...),
    usuario: str = Form(...),

    password: str = Form(None),

    grado_id: int = Form(...),
    division_id: int = Form(...),
    brigada_id: int = Form(...),
    batallon_id: int = Form(...),

    rol_id: int = Form(...),
    permisos: str = Form(...),

    foto: UploadFile = File(None)

):

    require_user_access(payload, "/usuarios/listado", "editar")

    nombre_completo = normalize_text(nombre_completo, "nombre_completo")
    correo = normalize_email(correo)
    usuario = normalize_text(usuario, "usuario")
    password = normalize_optional_password(password)
    permisos = parse_permisos(permisos)
    nueva_foto = None
    foto_anterior = None

    try:
        with get_conn() as conn:

            with conn.cursor() as cur:

                cur.execute("""
                SELECT foto
                FROM usuarios
                WHERE id=%s
                """,(usuario_id,))

                row = cur.fetchone()
                if not row:
                    raise HTTPException(status_code=404, detail="Usuario no existe")

                foto_anterior = row[0]
                ensure_unique_user_fields(cur, usuario, correo, exclude_user_id=usuario_id)

                if password:

                    password_hash = pwd_context.hash(password)

                    cur.execute("""
                    UPDATE usuarios
                    SET
                        nombre_completo=%s,
                        correo=%s,
                        usuario=%s,
                        password_hash=%s,
                        grado_id=%s,
                        division_id=%s,
                        brigada_id=%s,
                        batallon_id=%s
                    WHERE id=%s
                    """,(
                        nombre_completo,
                        correo,
                        usuario,
                        password_hash,
                        grado_id,
                        division_id,
                        brigada_id,
                        batallon_id,
                        usuario_id
                    ))

                else:

                    cur.execute("""
                    UPDATE usuarios
                    SET
                        nombre_completo=%s,
                        correo=%s,
                        usuario=%s,
                        grado_id=%s,
                        division_id=%s,
                        brigada_id=%s,
                        batallon_id=%s
                    WHERE id=%s
                    """,(
                        nombre_completo,
                        correo,
                        usuario,
                        grado_id,
                        division_id,
                        brigada_id,
                        batallon_id,
                        usuario_id
                    ))

                if foto:
                    nueva_foto = save_photo(foto, usuario_id)
                    cur.execute("""
                    UPDATE usuarios
                    SET foto=%s
                    WHERE id=%s
                    """,(nueva_foto,usuario_id))

                cur.execute("""
                DELETE FROM usuario_rol
                WHERE usuario_id=%s
                """,(usuario_id,))

                cur.execute("""
                INSERT INTO usuario_rol(usuario_id,rol_id)
                VALUES (%s,%s)
                """,(usuario_id,rol_id))

                cur.execute("""
                DELETE FROM usuario_pagina
                WHERE usuario_id=%s
                """,(usuario_id,))

                for p in permisos:

                    cur.execute("""
                    INSERT INTO usuario_pagina
                    (
                        usuario_id,
                        pagina_id,
                        tiene_permiso,
                        puede_ver,
                        puede_crear,
                        puede_editar,
                        puede_eliminar
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                    """,(
                        usuario_id,
                        p["id"],
                        p["tiene_permiso"],
                        p["ver"],
                        p["crear"],
                        p["editar"],
                        p["eliminar"]
                    ))

            conn.commit()
    except HTTPException:
        if nueva_foto:
            safe_remove_photo(nueva_foto)
        raise
    except psycopg.Error:
        if nueva_foto:
            safe_remove_photo(nueva_foto)
        logger.exception("Error de base de datos actualizando usuario")
        raise HTTPException(status_code=500, detail="Error interno del servidor")
    except Exception:
        if nueva_foto:
            safe_remove_photo(nueva_foto)
        logger.exception("Error no controlado actualizando usuario")
        raise HTTPException(status_code=500, detail="Error interno del servidor")

    if nueva_foto and foto_anterior and foto_anterior != nueva_foto:
        safe_remove_photo(foto_anterior)

    return {"mensaje":"usuario actualizado"}

# =========================================================
# REGISTRAR ROUTER
# =========================================================

app.include_router(router)


# =========================================================
# CERRAR POOL
# =========================================================

@app.on_event("shutdown")
def shutdown():
    pool.close()
