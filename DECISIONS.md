# Decisiones de diseño

Este documento recoge las decisiones técnicas más relevantes que tomé durante el desarrollo, por qué elegí cada approach y qué alternativas descarté.

---

## 1. Service Layer en vez de poner lógica en los views

La primera decisión fue no seguir el patrón "gordo" de DRF donde toda la lógica vive en el `ViewSet` o directamente en el `view`. Eso funciona para CRUDs sencillos, pero aquí tenía reglas como validar el límite de dispositivos por plataforma, emitir un JWT con el `platform_id` embebido, o rechazar login a usuarios inactivos según la configuración de cada plataforma. Meter todo eso en el view lo iba a convertir en un desastre en poco tiempo.

**Lo que consideré:**

- **DRF clásico (todo en views):** rápido de arrancar, pero la lógica de negocio mezclada con el manejo HTTP hace que sea casi imposible testear sin levantar toda la pila de request/response.
- **Repository + Service Layer:** la opción más completa, donde además abstraes el acceso a la base de datos detrás de repositorios. La descarté porque el ORM de Django ya es en sí mismo una capa de abstracción bastante buena. Agregar repositorios encima hubiera sido escribir el doble de código para obtener el mismo resultado.
- **Service Layer simple:** el punto medio que elegí. Los `views.py` solo parsean el request y devuelven la response. Toda la lógica de negocio vive en `services.py`, que recibe tipos Python simples y no sabe nada de HTTP. Si mañana quiero testear `register()` o `login()` no necesito simular un request.

---

## 2. PlatformUser como modelo propio en vez de extender el User de Django

Django trae su propio sistema de usuarios (`AbstractUser`, `AbstractBaseUser`) y la tentación obvia era usarlo. Pero el requisito era que el mismo email pudiera existir en múltiples plataformas de forma independiente. El sistema de auth de Django asume que el email (o username) es único globalmente, lo cual choca directo con ese requisito.

**Lo que consideré:**

- **Extender `AbstractBaseUser` con `AUTH_USER_MODEL`:** hubiera dado acceso al sistema de permisos de Django y a las utilidades de hashing de contraseñas de forma más integrada. El problema es que `AUTH_USER_MODEL` es una configuración global — solo puedes tener un modelo de usuario en todo el proyecto, y ese modelo tiene que funcionar con el admin de Django, con los signals de auth, con todo. Hacer que ese modelo entienda el concepto de "soy el mismo email pero en plataformas distintas" requería demasiada ingeniería encima de lo que Django da por defecto.
- **User de Django + tabla intermedia `PlatformUser`:** una opción interesante donde el `User` de Django maneja la identidad global y `PlatformUser` agrega el contexto de plataforma. El problema es que la autenticación hubiera necesitado dos queries siempre (buscar el User, luego el PlatformUser), y la lógica de "este usuario existe en esta plataforma con esta contraseña" se hubiera partido en dos modelos.
- **Modelo `PlatformUser` propio:** lo que terminé haciendo. Un modelo limpio con `(email, platform)` como identidad única, usando `make_password` y `check_password` de Django para el hashing sin necesitar toda la infraestructura de auth. La única "deuda" es que hay que agregar la propiedad `is_authenticated` manualmente para que DRF no se queje.

---

## 3. JWT manual con PyJWT en vez de una librería como simplejwt

Hay librerías que te dan JWT de caja, la más popular siendo `djangorestframework-simplejwt`. La descarté porque simplejwt está diseñado para trabajar con el User de Django — sus tokens asumen que el sujeto es un Django User con `id` y `username`. Aquí necesitaba incluir `platform_id` en el payload como ciudadano de primera clase, porque un token de la Plataforma A no puede ser válido en la Plataforma B.

**Lo que consideré:**

- **djangorestframework-simplejwt:** conveniente para el caso estándar, pero customizarlo para incluir y validar `platform_id` requería sobrescribir los serializers de token, el backend de autenticación y los claims. A ese punto ya estaba escribiendo casi lo mismo que haría desde cero pero con más capas de abstracción encima.
- **PyJWT directo:** lo que elegí. Escribí `issue_token()` y `decode_token()` en `core/authentication.py` — son funciones de menos de 15 líneas cada una. El `JWTAuthentication` que valida el token en cada request también es simple y completamente legible. Además, cualquier dev que lea el código entiende exactamente qué hay en el token sin tener que leer documentación de una librería externa.

---

## Reglas configurables por plataforma

Cada `Platform` tiene un campo `config` de tipo `JSONField` donde se guardan las reglas de negocio:

```json
{
  "max_devices": 5,
  "allow_inactive_login": false
}
```

El modelo expone un método `get_config(key, default)` que los servicios consultan directamente. Por ejemplo, en `devices/services.py` se lee `max_devices` antes de registrar un dispositivo, y en `users/services.py` se lee `allow_inactive_login` antes de hacer login.

**Por qué este approach y no otro:**

Consideré tener un modelo separado `PlatformRule` con filas tipo `(platform, key, value)`. Eso es más "correcto" en términos de normalización de base de datos, pero para reglas de configuración que son pocas, homogéneas y que se leen juntas, un JSONField es mucho más práctico. No necesitas hacer un JOIN ni reconstruir un diccionario desde múltiples filas — simplemente lees el campo y ya tienes todo el mapa de configuración. Si el día de mañana se agregan nuevas reglas, no hace falta ninguna migración: solo empezar a leer el nuevo key con su default.

El truco está en que los servicios siempre usan `get_config(key, default)` con un valor por defecto sensato. Así, una plataforma que no configure nada funciona igual con el comportamiento base, y una que configure explícitamente sobreescribe ese default.

---

## Sistema de notificaciones y extensibilidad

El flujo que implementé es: **Django signal → Celery task → Handler**.

Cuando se crea un `PlatformUser`, el signal `post_save` dispara la task de Celery `send_notification`. La task itera los canales configurados (`log`, `email`, etc.), llama al handler correspondiente, y guarda un registro en la tabla `Notification`.

**Por qué este diseño:**

Lo más importante era no acoplar el módulo de usuarios al de notificaciones. Si mañana alguien decide que los registros no deben notificarse, o que hay que agregar un canal de SMS, no debería tocar `users/services.py`. El signal actúa como un contrato: "ocurrió este evento, quien quiera reaccionar que lo haga". El módulo de notificaciones escucha ese contrato de forma independiente.

Para hacer los handlers extensibles usé una clase base abstracta `BaseNotificationHandler` con un método `send()`. Cada canal implementa esa interfaz y se registra en el `HANDLER_REGISTRY`. Agregar un canal nuevo — por ejemplo SMS — es crear una clase `SmsHandler` y agregar una línea en el registro. No hay que modificar la task, ni los signals, ni ningún otro archivo.

**Lo que consideré descartar:**

- **Llamar directamente al handler desde el service de users:** simple pero acoplado. Si el EmailHandler falla, falla el registro. Si el servicio de email está caído, el usuario no puede registrarse.
- **Webhooks externos:** demasiado para el scope actual.
- **Celery con signals:** lo que elegí. Las notificaciones se procesan de forma asíncrona, el registro del usuario no depende de que el email llegue bien, y se puede agregar reintentos desde Celery si hace falta.

---

## Qué haría diferente con 1 millón de usuarios

**Base de datos:** Claramente por rapidez de la prueba se hizo en SQLite, se obvia que lo Migraría a PostgreSQL o 
la base de datos relacional que se requiera, también si se necesita almacenar las notificaciones se podría implementar una base de datos NoSQL como mongoDB o Elasticsearch que tengo más experiencia.

**JWT y sesiones:** con esa escala necesitaría invalidación de tokens. Hoy si un usuario cambia su contraseña, el token viejo sigue siendo válido 24 horas. Agregaría una lista negra de tokens en Redis con TTL, o migrar a tokens de vida muy corta (15 min) con refresh tokens.

**Caché:** las plataformas y su configuración se leen en cada request autenticado. Con un millón de usuarios eso son millones de queries al día a una tabla que cambia muy poco. Pondría la config de cada plataforma en Redis con un TTL razonable e invalidación manual cuando se actualiza.

**Celery:** aumentaría los workers y segmentaría las queues — una queue de alta prioridad para notificaciones de registro y otra de baja prioridad para notificaciones menos críticas.

**Rate limiting:** agregaría límites por IP en los endpoints de register y login para evitar ataques de fuerza bruta. Django tiene middleware para esto o se puede hacer con Nginx upstream.

**Autenticación:** el endpoint de login bajo carga podría ser un bottleneck porque el hashing de contraseñas (bcrypt) es computacionalmente caro por diseño. Evaluaría mover ese endpoint a un servicio separado con instancias dedicadas.

---

## Qué parte movería primero a un microservicio FastAPI

El módulo de **notificaciones**, claramente.

Tiene sentido porque ya está desacoplado del resto — se comunica únicamente a través de la task de Celery, no tiene dependencias directas con platforms, users o devices más allá de leer un `PlatformUser` por ID. Extraerlo a un microservicio FastAPI sería relativamente limpio: el worker de Celery existente consumiría un mensaje de la queue y haría un HTTP call al nuevo servicio, o directamente el nuevo servicio expone un worker que consume la queue.

FastAPI encaja bien aquí porque las notificaciones son operaciones I/O intensivas (llamadas a APIs externas de email, SMS, push) donde el modelo async de FastAPI con HTTPX brilla. Además, al ser un servicio independiente se puede escalar, deployar y fallar sin afectar el core de la API.

Lo segundo que movería sería el módulo de **autenticación** — `users/services.py` con `register()` y `login()`. Es el endpoint más sensible en términos de seguridad y carga, y tenerlo aislado permite aplicarle políticas específicas de rate limiting, WAF y monitoreo sin afectar el resto del sistema.
