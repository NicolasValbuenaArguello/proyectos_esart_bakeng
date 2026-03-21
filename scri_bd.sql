-- =====================================================
-- TABLA: DIVISIONES
-- =====================================================

CREATE TABLE IF NOT EXISTS divisiones (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(50) UNIQUE NOT NULL,
    nombre VARCHAR(150),
    creada_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO divisiones (codigo) VALUES
('CEDOC'),('COLOG'),('DIV01'),('DIV02'),('DIV03'),
('DIV04'),('DIV05'),('DIV06'),('DIV07'),('DIV08'),
('CAIMI'),('COING'),('DAVAA'),('COMAT'),('EJC')
ON CONFLICT DO NOTHING;

-- =====================================================
-- TABLA: BRIGADAS
-- =====================================================

CREATE TABLE IF NOT EXISTS brigadas (
    id SERIAL PRIMARY KEY,
    division_id INTEGER NOT NULL REFERENCES divisiones(id) ON DELETE CASCADE,
    codigo VARCHAR(50) NOT NULL,
    nombre VARCHAR(150),
    UNIQUE (division_id, codigo)
);
INSERT INTO brigadas (division_id, codigo)
SELECT d.id, b.codigo
FROM divisiones d
JOIN (
    VALUES
    ('CEDOC','CEMIL'),
    ('CEDOC','CENAE'),
    ('CEDOC','ESMIC'),

    ('COLOG','BRLOG1'),
    ('COLOG','BRLOG2'),
    ('COLOG','BRLOG3'),

    ('DIV01','BR10'),
    ('DIV01','FUTAM'),
    ('DIV01','BR12'),

    ('DIV02','BR01'),
    ('DIV02','BR05'),
    ('DIV02','BR30'),

    ('DIV03','BR03'),
    ('DIV03','BR23'),
    ('DIV03','BR29'),

    ('DIV04','BR07'),

    ('DIV05','BR08'),
    ('DIV05','BR09'),
    ('DIV05','BR13'),

    ('DIV06','BR12'),
    ('DIV06','BR26'),
    ('DIV06','BR27'),

    ('DIV07','BR04'),
    ('DIV07','BR11'),
    ('DIV07','BR15'),

    ('DIV08','BR16'),
    ('DIV08','BR18'),
    ('DIV08','BR28'),

    ('CAIMI','BASIM'),
    ('COING','BRING'),
    ('DAVAA','BRIAV25'),
    ('COMAT','BLICA')

) AS b(division_codigo, codigo)

ON d.codigo = b.division_codigo

ON CONFLICT DO NOTHING;

-- =====================================================
-- TABLA: BATALLONES
-- =====================================================

CREATE TABLE IF NOT EXISTS batallones (
    id SERIAL PRIMARY KEY,
    brigada_id INTEGER NOT NULL REFERENCES brigadas(id) ON DELETE CASCADE,
    codigo VARCHAR(50) NOT NULL,
    nombre VARCHAR(150),
    UNIQUE (brigada_id, codigo)
);
INSERT INTO batallones (brigada_id, codigo)
SELECT b.id, t.codigo
FROM brigadas b
JOIN (
    VALUES
    ('CEMIL','ESINF'),
    ('CEMIL','ESCAB'),
    ('CEMIL','ESART'),
    ('CEMIL','ESLAN'),
    ('CEMIL','ESASA'),
    ('CEMIL','ESTIR'),

    ('BR10','BAPOP'),
    ('BR10','BICAR'),
    ('BR10','BACOM1'),
    ('BR10','BAMAD3'),

    ('FUTAM','GMRON'),
    ('FUTAM','BAACA10'),
    ('FUTAM','BATAC'),
    ('FUTAM','BACAC'),
    ('FUTAM','GMMAT'),
    ('FUTAM','BASAC'),

    ('BR01','GMSIL'),
    ('BR01','BATAR'),
    ('BR01','BASPC01'),

    ('BR30','GMMAZ'),
    ('BR30','BACUC30'),

    ('BR03','BAPAL'),
    ('BR03','BICOD3'),

    ('BR23','GRULI8'),
    ('BR23','GMCAB'),

    ('BR29','GRULI8'),

    ('BR07','BICON51'),

    ('BR13','BAACA13'),
    ('BR13','BAMAR'),
    ('BR13','GMTEQ'),

    ('BR08','BAACA8'),

    ('BR26','BASPC26'),

    ('BR12','GMRIN'),
    ('BR12','BASPC12'),
    ('BR12','GRULI6'),

    ('BR27','BAACA27'),

    ('BR04','BASPC04'),
    ('BR04','GMCOR'),
    ('BR04','BAACA4'),

    ('BR11','BASPC11'),

    ('BR15','BIJUL15'),

    ('BR16','BASPC16'),

    ('BR18','GMRPI18'),
    ('BR18','BAMAM18'),

    ('BR28','BIPIN'),
    ('BR28','BASPC28'),

    ('BASIM','BINGE'),

    ('ESMIC','BASPC19'),

    ('BRING','BIADE80'),

    ('BRIAV25','BASPA25'),

    ('BLICA','GRULI6'),
    ('BLICA','GRULI7'),
    ('BLICA','GRULI8'),
    ('BLICA','GRULI9'),
    ('BLICA','GRULI11')

) AS t(brigada_codigo, codigo)

ON b.codigo = t.brigada_codigo

ON CONFLICT DO NOTHING;
-- =====================================================
-- TABLA: ROLES
-- =====================================================

CREATE TABLE IF NOT EXISTS roles (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) UNIQUE NOT NULL,
    descripcion TEXT
);

INSERT INTO roles (nombre,descripcion) VALUES
('SUPER','SUPER ADMIN'),
('ADMIN','ADMINISTRADOR'),
('USUARIO','OPERADOR')
ON CONFLICT DO NOTHING;



-- =====================================================
-- TABLA: PAGINAS
-- =====================================================

CREATE TABLE IF NOT EXISTS paginas (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(150) UNIQUE NOT NULL,
    ruta VARCHAR(200) UNIQUE NOT NULL,
    descripcion TEXT,
    activa BOOLEAN DEFAULT TRUE,
    creada_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO paginas (nombre,ruta,descripcion) VALUES
('Dashboard','/dashboard','Panel principal'),
('Usuarios Ingreso','/usuarios/nuevos','Administración usuarios'),
('Usuarios Listados','/usuarios/listado','Administración usuarios'),
('Personal','/personal/cargue','Cargue de personal'),
('Cursos Realizados','/cursos','Cursos realizados'),
('Unidades','/unidades','Gestión unidades'),
('Ordenes','/ordenes','Gestión ordenes'),
('Calendario','/calendario','Calendario'),
('Reportes','/reportes','Reportes'),
('Configuracion','/configuracion','Configuración')
ON CONFLICT DO NOTHING;



-- =====================================================
-- TABLA: GRADOS
-- =====================================================

CREATE TABLE IF NOT EXISTS grados (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) UNIQUE NOT NULL,
    abreviatura VARCHAR(20),
    nivel INTEGER NOT NULL
);

INSERT INTO grados(nombre,abreviatura,nivel) VALUES
('General','GR',0),
('Mayor General','MG',1),
('Brigadier General','BG',2),
('Coronel','CR',3),
('Teniente Coronel','TC',4),
('Mayor','MY',5),
('Capitán','CT',6),
('Teniente','TE',7),
('Subteniente','ST',8),
('Sargento Mayor','SM',9),
('Sargento Primero','SP',10),
('Sargento Segundo','SS',11),
('Cabo Primero','CP',12),
('Cabo Segundo','CS',13),
('Cabo Tercero','C3',14),
('Soldado Profesional','SLP',15),
('Civil','CIV',16)
ON CONFLICT DO NOTHING;



-- =====================================================
-- TABLA: USUARIOS
-- =====================================================

CREATE TABLE IF NOT EXISTS usuarios (
    id SERIAL PRIMARY KEY,

    nombre_completo VARCHAR(200) NOT NULL,
    correo VARCHAR(150) UNIQUE NOT NULL,
    usuario VARCHAR(100) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    foto VARCHAR(255),

    grado_id INTEGER REFERENCES grados(id),
    division_id INTEGER REFERENCES divisiones(id),
    brigada_id INTEGER REFERENCES brigadas(id),
    batallon_id INTEGER REFERENCES batallones(id),

    activo BOOLEAN DEFAULT TRUE,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);



-- =====================================================
-- TABLA: USUARIO_ROL
-- =====================================================

CREATE TABLE IF NOT EXISTS usuario_rol (
    usuario_id INTEGER REFERENCES usuarios(id) ON DELETE CASCADE,
    rol_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    PRIMARY KEY(usuario_id,rol_id)
);



-- =====================================================
-- TABLA: ROL_PAGINA
-- =====================================================

CREATE TABLE IF NOT EXISTS rol_pagina (
    rol_id INTEGER REFERENCES roles(id) ON DELETE CASCADE,
    pagina_id INTEGER REFERENCES paginas(id) ON DELETE CASCADE,

    tiene_permiso BOOLEAN DEFAULT TRUE,

    puede_ver BOOLEAN DEFAULT TRUE,
    puede_crear BOOLEAN DEFAULT FALSE,
    puede_editar BOOLEAN DEFAULT FALSE,
    puede_eliminar BOOLEAN DEFAULT FALSE,

    PRIMARY KEY(rol_id,pagina_id)
);



-- =====================================================
-- TABLA: USUARIO_PAGINA
-- =====================================================

CREATE TABLE IF NOT EXISTS usuario_pagina (
    usuario_id INTEGER REFERENCES usuarios(id) ON DELETE CASCADE,
    pagina_id INTEGER REFERENCES paginas(id) ON DELETE CASCADE,

    tiene_permiso BOOLEAN DEFAULT TRUE,

    puede_ver BOOLEAN DEFAULT TRUE,
    puede_crear BOOLEAN DEFAULT FALSE,
    puede_editar BOOLEAN DEFAULT FALSE,
    puede_eliminar BOOLEAN DEFAULT FALSE,

    PRIMARY KEY(usuario_id,pagina_id)
);



-- =====================================================
-- USUARIO ADMIN
-- =====================================================

INSERT INTO usuarios(
nombre_completo,
correo,
usuario,
password_hash,
division_id
)
VALUES(
'SUPER ADMIN SISTEMA',
'admin@ejercito.mil',
'admin',
'$2b$12$FE15whjzDoCcoroKuhSi6.gyayl6sXAjEr8rxTmqNckuijIk1N4vi',
(SELECT id FROM divisiones WHERE codigo='EJC')
)
ON CONFLICT DO NOTHING;



-- =====================================================
-- ROL SUPER
-- =====================================================

INSERT INTO usuario_rol
SELECT u.id,r.id
FROM usuarios u,roles r
WHERE u.usuario='admin'
AND r.nombre='SUPER'
ON CONFLICT DO NOTHING;



-- =====================================================
-- PERMISOS PARA SUPER
-- =====================================================

INSERT INTO rol_pagina
SELECT
r.id,
p.id,
TRUE,
TRUE,
TRUE,
TRUE,
TRUE
FROM roles r
CROSS JOIN paginas p
WHERE r.nombre='SUPER'
ON CONFLICT DO NOTHING;



-- =====================================================
-- INDICES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_usuario_login
ON usuarios(usuario,activo);

CREATE INDEX IF NOT EXISTS idx_usuario_rol
ON usuario_rol(usuario_id);

CREATE INDEX IF NOT EXISTS idx_rol_pagina
ON rol_pagina(rol_id);

CREATE INDEX IF NOT EXISTS idx_usuario_pagina
ON usuario_pagina(usuario_id);



-- =====================================================
-- TABLA: CURSO_REALIZADOS
-- =====================================================

CREATE TABLE IF NOT EXISTS curso_realizados (
    id BIGSERIAL PRIMARY KEY,
    grd VARCHAR(20) NOT NULL,
    nombre VARCHAR(200) NOT NULL,
    cedula VARCHAR(50) NOT NULL,
    curso VARCHAR(200) NOT NULL,
    anio INTEGER,
    fecha DATE,
    
    observacion TEXT,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_curso_realizados_cedula
ON curso_realizados(cedula);

CREATE INDEX IF NOT EXISTS idx_curso_realizados_anio
ON curso_realizados(anio);



-- =====================================================
-- TABLA: PERSONAL_CARTILLA
-- FUENTE: CSV OFICIALES / SUBOFICIALES
-- =====================================================

CREATE TABLE IF NOT EXISTS personal_cartilla (
    id BIGSERIAL PRIMARY KEY,
    tipo_personal VARCHAR(20) NOT NULL,
    archivo_origen VARCHAR(255),

    consecutivo INTEGER,
    grado VARCHAR(10),
    arma VARCHAR(10),
    especialidad VARCHAR(20),
    codigo_militar VARCHAR(20),
    apellidos_nombres VARCHAR(120) NOT NULL,
    cedula VARCHAR(20) NOT NULL,
    expedida_en VARCHAR(80),
    dpto_expedicion VARCHAR(80),
    estado_empleado VARCHAR(30),
    situacion_empleado VARCHAR(80),

    -- Se dejan como texto porque en los CSV vienen en formatos mixtos:
    -- dd/mm/yyyy, 5-jul-02, 05-DEC-08, etc.
    fecha_nacimiento VARCHAR(20),
    fecha_nacimiento_date DATE,
    lugar_nacimiento VARCHAR(80),
    dpto_nacimiento VARCHAR(80),

    nombre_unidad VARCHAR(150),
    sexo CHAR(1),
    estado_civil VARCHAR(10),
    tiempo_unidad_actual VARCHAR(10),
    ciudad VARCHAR(80),
    depto VARCHAR(80),
    unidad_labora VARCHAR(20),
    brigada VARCHAR(20),
    division VARCHAR(20),
    bloqueo VARCHAR(2),
    motivo_bloqueo VARCHAR(120),

    fecha_ingreso VARCHAR(20),
    fecha_ingreso_date DATE,
    fecha_ultima_ascenso VARCHAR(20),
    fecha_ultima_ascenso_date DATE,
    fecha_reintegro VARCHAR(20),
    fecha_reintegro_date DATE,
    fecha_ultimo_traslado VARCHAR(20),
    fecha_ultimo_traslado_date DATE,

    tiempo_servicio_anios INTEGER,
    tiempo_servicio_meses INTEGER,
    tiempo_servicio_dias INTEGER,
    tiempo_grado_meses INTEGER,
    meses INTEGER,

    unidad VARCHAR(20),
    sanidad NUMERIC(5,2),
    aptitud VARCHAR(30),

    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_personal_cartilla_tipo
ON personal_cartilla(tipo_personal);

CREATE INDEX IF NOT EXISTS idx_personal_cartilla_cedula
ON personal_cartilla(cedula);

CREATE INDEX IF NOT EXISTS idx_personal_cartilla_grado
ON personal_cartilla(grado);

CREATE INDEX IF NOT EXISTS idx_personal_cartilla_division
ON personal_cartilla(division);


-- =====================================================
-- FUNCION: NORMALIZAR FECHAS DE LOS CSV
-- Soporta formatos como:
-- 12/8/1969
-- 05/12/2008
-- 5-jul-02
-- 05-DEC-08
-- =====================================================

CREATE OR REPLACE FUNCTION normalizar_fecha_cartilla(fecha_texto TEXT)
RETURNS DATE
LANGUAGE plpgsql
AS $$
DECLARE
    valor TEXT;
    partes TEXT[];
    dia INTEGER;
    mes_texto TEXT;
    mes_num INTEGER;
    anio INTEGER;
BEGIN
    valor := upper(trim(coalesce(fecha_texto, '')));

    IF valor = '' THEN
        RETURN NULL;
    END IF;

    valor := replace(valor, '.', '/');

    IF valor ~ '^\d{1,2}/\d{1,2}/\d{4}$' THEN
        RETURN to_date(valor, 'DD/MM/YYYY');
    END IF;

    IF valor ~ '^\d{1,2}/\d{1,2}/\d{2}$' THEN
        RETURN to_date(valor, 'DD/MM/YY');
    END IF;

    IF valor ~ '^\d{1,2}-[A-Z]{3}-\d{2}$' THEN
        partes := regexp_split_to_array(valor, '-');
        dia := partes[1]::INTEGER;
        mes_texto := partes[2];
        anio := partes[3]::INTEGER;

        mes_num := CASE mes_texto
            WHEN 'ENE' THEN 1
            WHEN 'FEB' THEN 2
            WHEN 'MAR' THEN 3
            WHEN 'ABR' THEN 4
            WHEN 'MAY' THEN 5
            WHEN 'JUN' THEN 6
            WHEN 'JUL' THEN 7
            WHEN 'AGO' THEN 8
            WHEN 'SEP' THEN 9
            WHEN 'OCT' THEN 10
            WHEN 'NOV' THEN 11
            WHEN 'DIC' THEN 12
            WHEN 'JAN' THEN 1
            WHEN 'APR' THEN 4
            WHEN 'AUG' THEN 8
            WHEN 'DEC' THEN 12
            ELSE NULL
        END;

        IF mes_num IS NULL THEN
            RETURN NULL;
        END IF;

        IF anio <= 30 THEN
            anio := 2000 + anio;
        ELSE
            anio := 1900 + anio;
        END IF;

        RETURN make_date(anio, mes_num, dia);
    END IF;

    RETURN NULL;
END;
$$;


-- =====================================================
-- NORMALIZACION DE FECHAS
-- Ejecuta este UPDATE despues de cargar los CSV
-- =====================================================

/*
UPDATE personal_cartilla
SET
    fecha_nacimiento_date = normalizar_fecha_cartilla(fecha_nacimiento),
    fecha_ingreso_date = normalizar_fecha_cartilla(fecha_ingreso),
    fecha_ultima_ascenso_date = normalizar_fecha_cartilla(fecha_ultima_ascenso),
    fecha_reintegro_date = normalizar_fecha_cartilla(fecha_reintegro),
    fecha_ultimo_traslado_date = normalizar_fecha_cartilla(fecha_ultimo_traslado);
*/


-- =====================================================
-- OPCIONAL: DEJAR SOLO LAS COLUMNAS DATE
-- Ejecuta este bloque solo despues de validar que la
-- normalizacion quedo correcta y no necesitas el texto original.
-- =====================================================

/*
ALTER TABLE personal_cartilla
DROP COLUMN fecha_nacimiento,
DROP COLUMN fecha_ingreso,
DROP COLUMN fecha_ultima_ascenso,
DROP COLUMN fecha_reintegro,
DROP COLUMN fecha_ultimo_traslado;

ALTER TABLE personal_cartilla
RENAME COLUMN fecha_nacimiento_date TO fecha_nacimiento;

ALTER TABLE personal_cartilla
RENAME COLUMN fecha_ingreso_date TO fecha_ingreso;

ALTER TABLE personal_cartilla
RENAME COLUMN fecha_ultima_ascenso_date TO fecha_ultima_ascenso;

ALTER TABLE personal_cartilla
RENAME COLUMN fecha_reintegro_date TO fecha_reintegro;

ALTER TABLE personal_cartilla
RENAME COLUMN fecha_ultimo_traslado_date TO fecha_ultimo_traslado;
*/


-- =====================================================
-- TABLA STAGING PARA IMPORTAR LOS CSV
-- =====================================================

CREATE TABLE IF NOT EXISTS staging_personal_cartilla (
    consecutivo INTEGER,
    grado VARCHAR(10),
    arma VARCHAR(10),
    especialidad VARCHAR(20),
    codigo_militar VARCHAR(20),
    apellidos_nombres VARCHAR(120),
    cedula VARCHAR(20),
    expedida_en VARCHAR(80),
    dpto_expedicion VARCHAR(80),
    estado_empleado VARCHAR(30),
    situacion_empleado VARCHAR(80),
    fecha_nacimiento VARCHAR(20),
    lugar_nacimiento VARCHAR(80),
    dpto_nacimiento VARCHAR(80),
    nombre_unidad VARCHAR(150),
    sexo CHAR(1),
    estado_civil VARCHAR(10),
    tiempo_unidad_actual VARCHAR(10),
    ciudad VARCHAR(80),
    depto VARCHAR(80),
    unidad_labora VARCHAR(20),
    brigada VARCHAR(20),
    division VARCHAR(20),
    bloqueo VARCHAR(2),
    motivo_bloqueo VARCHAR(120),
    fecha_ingreso VARCHAR(20),
    fecha_ultima_ascenso VARCHAR(20),
    fecha_reintegro VARCHAR(20),
    fecha_ultimo_traslado VARCHAR(20),
    tiempo_servicio_anios INTEGER,
    tiempo_servicio_meses INTEGER,
    tiempo_servicio_dias INTEGER,
    tiempo_grado_meses INTEGER,
    meses INTEGER,
    unidad VARCHAR(20),
    sanidad NUMERIC(5,2),
    aptitud VARCHAR(30)
);


-- =====================================================
-- CARGA OPCIONAL DESDE CSV
-- Ajusta la ruta si vas a ejecutar esto desde otro equipo.
-- =====================================================

/*
TRUNCATE TABLE staging_personal_cartilla;

COPY staging_personal_cartilla (
    consecutivo,
    grado,
    arma,
    especialidad,
    codigo_militar,
    apellidos_nombres,
    cedula,
    expedida_en,
    dpto_expedicion,
    estado_empleado,
    situacion_empleado,
    fecha_nacimiento,
    lugar_nacimiento,
    dpto_nacimiento,
    nombre_unidad,
    sexo,
    estado_civil,
    tiempo_unidad_actual,
    ciudad,
    depto,
    unidad_labora,
    brigada,
    division,
    bloqueo,
    motivo_bloqueo,
    fecha_ingreso,
    fecha_ultima_ascenso,
    fecha_reintegro,
    fecha_ultimo_traslado,
    tiempo_servicio_anios,
    tiempo_servicio_meses,
    tiempo_servicio_dias,
    tiempo_grado_meses,
    meses,
    unidad,
    sanidad,
    aptitud
)
FROM 'D:/esart/bakeng/TIPO_CARTILLA_TXT_06112025202022 OFICIALES.csv'
WITH (
    FORMAT csv,
    HEADER true,
    DELIMITER ';',
    ENCODING 'WIN1252'
);

INSERT INTO personal_cartilla (
    tipo_personal,
    archivo_origen,
    consecutivo,
    grado,
    arma,
    especialidad,
    codigo_militar,
    apellidos_nombres,
    cedula,
    expedida_en,
    dpto_expedicion,
    estado_empleado,
    situacion_empleado,
    fecha_nacimiento,
    lugar_nacimiento,
    dpto_nacimiento,
    nombre_unidad,
    sexo,
    estado_civil,
    tiempo_unidad_actual,
    ciudad,
    depto,
    unidad_labora,
    brigada,
    division,
    bloqueo,
    motivo_bloqueo,
    fecha_ingreso,
    fecha_ultima_ascenso,
    fecha_reintegro,
    fecha_ultimo_traslado,
    tiempo_servicio_anios,
    tiempo_servicio_meses,
    tiempo_servicio_dias,
    tiempo_grado_meses,
    meses,
    unidad,
    sanidad,
    aptitud
)
SELECT
    'OFICIALES',
    'TIPO_CARTILLA_TXT_06112025202022 OFICIALES.csv',
    consecutivo,
    grado,
    arma,
    especialidad,
    codigo_militar,
    apellidos_nombres,
    cedula,
    expedida_en,
    dpto_expedicion,
    estado_empleado,
    situacion_empleado,
    fecha_nacimiento,
    lugar_nacimiento,
    dpto_nacimiento,
    nombre_unidad,
    sexo,
    estado_civil,
    tiempo_unidad_actual,
    ciudad,
    depto,
    unidad_labora,
    brigada,
    division,
    bloqueo,
    motivo_bloqueo,
    fecha_ingreso,
    fecha_ultima_ascenso,
    fecha_reintegro,
    fecha_ultimo_traslado,
    tiempo_servicio_anios,
    tiempo_servicio_meses,
    tiempo_servicio_dias,
    tiempo_grado_meses,
    meses,
    unidad,
    sanidad,
    aptitud
FROM staging_personal_cartilla;

TRUNCATE TABLE staging_personal_cartilla;

COPY staging_personal_cartilla (
    consecutivo,
    grado,
    arma,
    especialidad,
    codigo_militar,
    apellidos_nombres,
    cedula,
    expedida_en,
    dpto_expedicion,
    estado_empleado,
    situacion_empleado,
    fecha_nacimiento,
    lugar_nacimiento,
    dpto_nacimiento,
    nombre_unidad,
    sexo,
    estado_civil,
    tiempo_unidad_actual,
    ciudad,
    depto,
    unidad_labora,
    brigada,
    division,
    bloqueo,
    motivo_bloqueo,
    fecha_ingreso,
    fecha_ultima_ascenso,
    fecha_reintegro,
    fecha_ultimo_traslado,
    tiempo_servicio_anios,
    tiempo_servicio_meses,
    tiempo_servicio_dias,
    tiempo_grado_meses,
    meses,
    unidad,
    sanidad,
    aptitud
)
FROM 'D:/esart/bakeng/TIPO_CARTILLA_TXT_06112025193231 SUBOFICIALES.csv'
WITH (
    FORMAT csv,
    HEADER true,
    DELIMITER ';',
    ENCODING 'WIN1252'
);

INSERT INTO personal_cartilla (
    tipo_personal,
    archivo_origen,
    consecutivo,
    grado,
    arma,
    especialidad,
    codigo_militar,
    apellidos_nombres,
    cedula,
    expedida_en,
    dpto_expedicion,
    estado_empleado,
    situacion_empleado,
    fecha_nacimiento,
    lugar_nacimiento,
    dpto_nacimiento,
    nombre_unidad,
    sexo,
    estado_civil,
    tiempo_unidad_actual,
    ciudad,
    depto,
    unidad_labora,
    brigada,
    division,
    bloqueo,
    motivo_bloqueo,
    fecha_ingreso,
    fecha_ultima_ascenso,
    fecha_reintegro,
    fecha_ultimo_traslado,
    tiempo_servicio_anios,
    tiempo_servicio_meses,
    tiempo_servicio_dias,
    tiempo_grado_meses,
    meses,
    unidad,
    sanidad,
    aptitud
)
SELECT
    'SUBOFICIALES',
    'TIPO_CARTILLA_TXT_06112025193231 SUBOFICIALES.csv',
    consecutivo,
    grado,
    arma,
    especialidad,
    codigo_militar,
    apellidos_nombres,
    cedula,
    expedida_en,
    dpto_expedicion,
    estado_empleado,
    situacion_empleado,
    fecha_nacimiento,
    lugar_nacimiento,
    dpto_nacimiento,
    nombre_unidad,
    sexo,
    estado_civil,
    tiempo_unidad_actual,
    ciudad,
    depto,
    unidad_labora,
    brigada,
    division,
    bloqueo,
    motivo_bloqueo,
    fecha_ingreso,
    fecha_ultima_ascenso,
    fecha_reintegro,
    fecha_ultimo_traslado,
    tiempo_servicio_anios,
    tiempo_servicio_meses,
    tiempo_servicio_dias,
    tiempo_grado_meses,
    meses,
    unidad,
    sanidad,
    aptitud
FROM staging_personal_cartilla;
*/
