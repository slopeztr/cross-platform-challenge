# Cross-Platform Challenge — Backend API

API REST construida con **Django 6** y **Django REST Framework** que implementa autenticación JWT multi-plataforma y gestión de dispositivos por usuario.

---

## Tabla de contenidos

1. [Stack tecnológico](#stack-tecnológico)
2. [Patrón de diseño y arquitectura](#patrón-de-diseño-y-arquitectura)
3. [Estructura de carpetas](#estructura-de-carpetas)
4. [Instalación y ejecución](#instalación-y-ejecución)
5. [Variables de entorno](#variables-de-entorno)
6. [Pasos de prueba end-to-end](#pasos-de-prueba-end-to-end)
   - [1. Crear una plataforma](#1-crear-una-plataforma)
   - [2. Registrar usuario admin](#2-registrar-usuario-admin)
   - [3. Obtener token JWT](#3-obtener-token-jwt)
   - [4. Registrar usuario normal](#4-registrar-usuario-normal)
   - [5. Gestionar dispositivos](#5-gestionar-dispositivos)
6. [Referencia de endpoints](#referencia-de-endpoints)

---

## Stack tecnológico

| Capa | Tecnología |
|------|-----------|
| Lenguaje | Python 3.12 |
| Framework | Django 6 + Django REST Framework |
| Autenticación | JWT manual (PyJWT) |
| Base de datos | SQLite |
| Cola de tareas | Celery 5 |
| Broker | Redis 7 |
| Servidor ASGI | Uvicorn |
| Documentación | drf-spectacular (Swagger UI / ReDoc) |
| Contenedores | Docker + Docker Compose |

---

## Patrón de diseño y arquitectura

El proyecto implementa el patrón **Service Layer** dentro de una estructura de apps Django por dominio.

### Responsabilidades por capa

| Capa | Archivo | Responsabilidad |
|------|---------|-----------------|
| **HTTP** | `views.py` | Parsear request, validar con serializer, devolver response |
| **Negocio** | `services.py` | Lógica de negocio, validaciones, reglas por plataforma |
| **Datos** | `models.py` | Definición de modelos y acceso ORM |
| **Contrato** | `serializers.py` | Validación de entrada y serialización de salida |
| **Transversal** | `core/` | JWT, permisos y manejo de errores global |

### Reglas de arquitectura

- Los `views.py` **nunca** contienen lógica de negocio ni queries ORM directas.
- Los `services.py` reciben tipos Python simples (no objetos `Request`), lo que los hace testeables sin HTTP.
- El JWT incluye `platform_id` en el payload — un token emitido en una plataforma no es válido en otra.
- Las reglas de negocio de cada plataforma (`max_devices`, `allow_inactive_login`) se almacenan como JSON en el modelo `Platform` y se consultan desde los servicios.
- Las notificaciones se disparan via **Django signals → Celery tasks**, sin acoplar el módulo de usuarios al de notificaciones.

---

## Estructura de carpetas

```
.
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── manage.py
└── apps/                          ← Paquete principal Django
    ├── settings.py
    ├── urls.py
    ├── celery.py                  ← Configuración de Celery
    │
    ├── core/                      ← Utilidades transversales
    │   ├── authentication.py      ← JWT: issue_token(), decode_token(), JWTAuthentication
    │   ├── permissions.py         ← IsAdminUser (permiso por rol)
    │   ├── exceptions.py          ← Handler global de errores DRF
    │   └── schema.py              ← Hook para filtrar endpoints del schema OpenAPI
    │
    ├── platforms/                 ← Gestión de plataformas
    │   ├── models.py              ← Platform (name, config JSON, is_active)
    │   ├── serializers.py         ← PlatformSerializer, PlatformUpdateSerializer
    │   ├── services.py            ← create(), list_all(), get(), update(), deactivate()
    │   ├── views.py               ← CRUD (requiere rol admin)
    │   └── urls.py
    │
    ├── users/                     ← Autenticación por plataforma
    │   ├── models.py              ← PlatformUser (email + platform = identidad única)
    │   ├── serializers.py         ← RegisterSerializer, LoginSerializer
    │   ├── services.py            ← register(), login()
    │   ├── views.py               ← RegisterView, LoginView (públicos)
    │   └── urls.py
    │
    ├── devices/                   ← Gestión de dispositivos
    │   ├── models.py              ← Device (ligado a PlatformUser)
    │   ├── serializers.py         ← DeviceSerializer, DeviceCreateSerializer
    │   ├── services.py            ← list_for_user(), register(), update(), delete()
    │   ├── views.py               ← CRUD (requiere JWT)
    │   └── urls.py
    │
    └── notifications/             ← Sistema de notificaciones extensible
        ├── models.py              ← Notification (log de eventos enviados)
        ├── handlers.py            ← BaseHandler, LogHandler, EmailHandler
        ├── tasks.py               ← Celery task: send_notification()
        └── signals.py             ← post_save PlatformUser → dispara la task
```

---

## Instalación y ejecución

### Prerrequisitos

- Docker
- Docker Compose

### 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd cross-platform-challenge
```

### 2. Crear el archivo de variables de entorno

```bash
cp .env.example .env
```

> El `.env.example` ya trae valores funcionales para desarrollo local. En producción reemplaza `SECRET_KEY` por una clave segura y pon `DEBUG=False`.

### 3. Levantar los servicios

```bash
docker-compose -f docker-compose.yml up -d
```

Esto levanta tres servicios:

| Servicio | Descripción | Puerto |
|----------|-------------|--------|
| `api` | Servidor Django + Uvicorn | `80` |
| `worker` | Celery worker | — |
| `redis` | Broker de mensajería | interno |

> **La base de datos se crea automáticamente.** Al arrancar, el servicio `api` ejecuta `python manage.py migrate` antes de iniciar el servidor. Si es la primera vez y no existe el archivo `db.sqlite3`, Django lo crea solo.

### 4. Verificar que todo funciona

```bash
docker-compose -f docker-compose.yml logs api
```

Deberías ver algo como:

```
Applying platforms.0001_initial... OK
Applying users.0001_initial... OK
...
INFO:     Application startup complete.
```

Abre en el navegador:

- **Swagger UI:** http://localhost/api/docs/
- **ReDoc:** http://localhost/api/redoc/

---

## Variables de entorno

Copia `.env.example` a `.env` y ajusta los valores según tu entorno.

| Variable | Descripción | Valor por defecto |
|----------|-------------|-------------------|
| `SECRET_KEY` | Clave secreta de Django para firmar tokens y sesiones. **Cámbiala en producción.** | valor inseguro de ejemplo |
| `DEBUG` | Modo debug de Django. Muestra errores detallados. Usar `False` en producción. | `True` |
| `ALLOWED_HOSTS` | Hosts permitidos separados por coma. Usar `*` solo en desarrollo. | `*` |
| `CELERY_BROKER_URL` | URL del broker de mensajería para Celery. Apunta al servicio Redis del compose. | `redis://redis:6379/0` |
| `CELERY_RESULT_BACKEND` | URL donde Celery guarda los resultados de las tasks. | `redis://redis:6379/0` |

> **Nota:** si cambias `CELERY_BROKER_URL` para apuntar a un Redis externo, asegúrate de que el servicio `worker` también tenga acceso a esa URL.

---

## Pasos de prueba end-to-end

> Todos los ejemplos usan `curl`. También puedes ejecutarlos directamente desde el Swagger UI en http://localhost/api/docs/

---

### 1. Crear una plataforma

> **Nota:** Este endpoint requiere autenticación con rol `admin`. En un entorno nuevo, crear primero la plataforma desde Django Admin o temporalmente registrar un usuario admin antes.
> Para simplificar el primer setup, la plataforma se puede crear con cualquier usuario admin.

```bash
curl -X POST http://localhost/api/platforms/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token_admin>" \
  -d '{
    "name": "Plataforma A",
    "config": {
      "max_devices": 3,
      "allow_inactive_login": false
    }
  }'
```

**Respuesta:**
```json
{
  "id": 1,
  "name": "Plataforma A",
  "config": {
    "max_devices": 3,
    "allow_inactive_login": false
  },
  "is_active": true,
  "created_at": "2026-04-24T12:00:00Z"
}
```

---

### 2. Registrar usuario admin

```bash
curl -X POST http://localhost/api/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "admin1234",
    "platform_id": 1,
    "role": "admin"
  }'
```

**Respuesta:**
```json
{
  "user_id": 1,
  "email": "admin@example.com",
  "token": "<jwt_token>"
}
```

> El token recibido ya es válido. Úsalo para gestionar plataformas.

---

### 3. Obtener token JWT

Para obtener un nuevo token (login):

```bash
curl -X POST http://localhost/api/users/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "admin1234",
    "platform_id": 1
  }'
```

**Respuesta:**
```json
{
  "user_id": 1,
  "email": "admin@example.com",
  "token": "<jwt_token>"
}
```

> El token es válido por **24 horas** y está vinculado a la plataforma — no puede usarse en otra plataforma.

---

### 4. Registrar usuario normal

```bash
curl -X POST http://localhost/api/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "user1234",
    "platform_id": 1,
    "role": "user"
  }'
```

> El campo `role` es opcional y por defecto es `"user"`.

---

### 5. Gestionar dispositivos

#### Registrar un dispositivo

```bash
curl -X POST http://localhost/api/devices/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <jwt_token>" \
  -d '{
    "name": "Mi laptop",
    "ip_address": "192.168.1.10"
  }'
```

**Respuesta:**
```json
{
  "id": 1,
  "name": "Mi laptop",
  "ip_address": "192.168.1.10",
  "is_active": true,
  "last_seen": "2026-04-24T12:00:00Z",
  "created_at": "2026-04-24T12:00:00Z"
}
```

> Si se supera el límite `max_devices` de la plataforma, el sistema responde con `400 Bad Request`.

#### Listar dispositivos del usuario autenticado

```bash
curl http://localhost/api/devices/ \
  -H "Authorization: Bearer <jwt_token>"
```

#### Actualizar un dispositivo

```bash
curl -X PATCH http://localhost/api/devices/1/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <jwt_token>" \
  -d '{
    "is_active": false
  }'
```

#### Eliminar un dispositivo

```bash
curl -X DELETE http://localhost/api/devices/1/ \
  -H "Authorization: Bearer <jwt_token>"
```

---

## Referencia de endpoints

### Plataformas — requiere rol `admin`

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/platforms/` | Lista todas las plataformas |
| `POST` | `/api/platforms/` | Crea una plataforma con reglas de negocio |
| `GET` | `/api/platforms/{id}/` | Detalle de una plataforma |
| `PATCH` | `/api/platforms/{id}/` | Actualiza nombre o configuración |
| `DELETE` | `/api/platforms/{id}/` | Desactiva la plataforma (soft delete) |

### Usuarios — públicos

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `POST` | `/api/users/register/` | Registra un usuario en una plataforma |
| `POST` | `/api/users/login/` | Devuelve un JWT vinculado a la plataforma |

### Dispositivos — requiere JWT

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `GET` | `/api/devices/` | Lista los dispositivos del usuario autenticado |
| `POST` | `/api/devices/` | Registra un nuevo dispositivo |
| `PATCH` | `/api/devices/{id}/` | Actualiza nombre, IP o estado activo |
| `DELETE` | `/api/devices/{id}/` | Elimina un dispositivo |

### Documentación

| Endpoint | Descripción |
|----------|-------------|
| `/api/docs/` | Swagger UI interactivo |
| `/api/redoc/` | ReDoc |
