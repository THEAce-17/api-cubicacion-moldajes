# API Cubicación y Moldajes

[![Tests](https://github.com/THEAce-17/api-cubicacion-moldajes/actions/workflows/tests.yml/badge.svg)](https://github.com/THEAce-17/api-cubicacion-moldajes/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/Django%20REST%20Framework-3.15%2B-A30000)
![Licencia](https://img.shields.io/badge/licencia-MIT-green)

**[Documentación en línea (Swagger)](https://api-cubicacion-moldajes.onrender.com/api/docs/)** · **[Panel en React que la consume](https://theace-17.github.io/panel-obras-react/)**

> Servidor gratuito: la primera visita puede tardar hasta 1 minuto mientras despierta.

API REST para **cubicar elementos de hormigón armado** (losas, muros, pilares, vigas y fundaciones), calcular la **superficie de moldaje** y estimar el **presupuesto** de una obra.

Nace de mi experiencia como maestro y supervisor de moldajes en edificación: la cubicación que normalmente se hace a mano o en planilla, ahora disponible como servicio que cualquier aplicación (web, móvil o planilla) puede consumir.

---

## Funcionalidades

- **Registro e inicio de sesión con JWT** (token de acceso y de refresco).
- **CRUD de obras**: cada usuario ve y modifica solo sus propias obras.
- **CRUD de elementos**: volumen (m³) y moldaje (m²) calculados automáticamente.
- **Resumen por obra**: totales por tipo de elemento, desperdicio de hormigón y presupuesto en CLP.
- **Cálculo rápido sin cuenta**: `POST /api/calcular/` para cubicar un elemento sin guardarlo.
- **Filtros, búsqueda, orden y paginación** (`?tipo=muro`, `?search=M-1`, `?ordering=codigo`).
- **Documentación interactiva** con Swagger UI y ReDoc (OpenAPI 3).
- **Asistente con IA**: describe elementos en lenguaje de obra ("muro de 6 por 2,40, espesor 20") o sube la foto de un plano, y recibe una propuesta validada para confirmar.
- **Servidor MCP**: Claude, ChatGPT o Gemini pueden consultar y cubicar tus obras como herramientas.
- **53 tests automatizados** y **evaluación del asistente** con 30 casos reales de obra, en GitHub Actions en cada `push`.

## Tecnologías

| Capa | Herramienta |
|------|-------------|
| Lenguaje | Python 3.10+ |
| Framework | Django 5.2 LTS + Django REST Framework |
| Autenticación | djangorestframework-simplejwt |
| Documentación | drf-spectacular (OpenAPI / Swagger) |
| Filtros | django-filter |
| Base de datos | SQLite (o PostgreSQL vía `DATABASE_URL`) |
| Producción | Gunicorn + WhiteNoise, CORS con django-cors-headers |
| Despliegue | Render (Blueprint `render.yaml`) |
| IA | Google Gemini (plan gratuito), Anthropic Claude y proveedores compatibles con OpenAI · salidas estructuradas con Pydantic |
| Agentes | Model Context Protocol (SDK oficial `mcp` 2.x) |
| CI | GitHub Actions |

## Cómo se calcula

Todas las medidas van en **metros**. El significado de cada medida depende del tipo de elemento:

| Tipo | `largo` | `ancho` | `alto` | Moldaje considerado |
|------|---------|---------|--------|---------------------|
| `losa` | largo | ancho | espesor | fondo + bordes |
| `muro` | largo | espesor | altura | 2 caras + 2 cabezas |
| `pilar` | lado A | lado B | altura | 4 caras |
| `viga` | luz | base | peralte | fondo + 2 costados |
| `fundacion` | largo | ancho | altura | perímetro (fondo = terreno) |

> Cálculo simplificado tipo cubicación rápida: no descuenta intersecciones entre elementos ni vanos.

**Ejemplo:** muro de 6 m × 0,20 m × 2,40 m → **2,880 m³** de hormigón y **29,760 m²** de moldaje.

## Instalación

### Opción rápida en Windows (doble clic)

1. `verificar_requisitos.bat`: revisa que tengas Python y Git.
2. `instalar.bat`: crea el entorno virtual, instala dependencias, crea la base de datos y carga datos de ejemplo.
3. `ejecutar.bat`: levanta el servidor y abre la documentación en el navegador.

Otros scripts: `ejecutar_tests.bat` (corre los tests) y `crear_admin.bat` (crea un usuario para `/admin/`).

### Opción manual (cualquier sistema)

```bash
git clone https://github.com/THEAce-17/api-cubicacion-moldajes.git
cd api-cubicacion-moldajes
python -m venv venv
# Windows: venv\Scripts\activate   |   Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
python scripts/generar_env.py
python manage.py migrate
python manage.py cargar_demo      # usuario demo / demo12345
python manage.py runserver
```

Abre **http://127.0.0.1:8000/api/docs/**.

## Endpoints

| Método | Ruta | Descripción | Auth |
|--------|------|-------------|------|
| POST | `/api/auth/registro/` | Crear cuenta | No |
| POST | `/api/auth/token/` | Obtener token JWT | No |
| POST | `/api/auth/token/refresh/` | Renovar token | No |
| POST | `/api/calcular/` | Cálculo rápido de un elemento | No |
| GET / POST | `/api/obras/` | Listar / crear obras | Sí |
| GET / PUT / PATCH / DELETE | `/api/obras/{id}/` | Detalle de obra | Sí |
| GET | `/api/obras/{id}/resumen/` | Totales y presupuesto | Sí |
| GET / POST | `/api/elementos/` | Listar / crear elementos | Sí |
| GET / PUT / PATCH / DELETE | `/api/elementos/{id}/` | Detalle de elemento | Sí |
| GET | `/api/docs/` | Swagger UI | No |
| GET | `/api/redoc/` | ReDoc | No |

### Ejemplo de uso

```bash
# 1. Obtener token
curl -X POST http://127.0.0.1:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "demo", "password": "demo12345"}'

# 2. Ver el resumen de la obra demo
curl http://127.0.0.1:8000/api/obras/1/resumen/ \
  -H "Authorization: Bearer <access_token>"
```

Respuesta (resumida):

```json
{
  "obra": "Casa demo 2 pisos",
  "totales": {
    "volumen_m3": "31.752",
    "desperdicio_pct": "5.00",
    "volumen_con_desperdicio_m3": "33.340",
    "moldaje_m2": "266.280"
  },
  "presupuesto_clp": { "hormigon": 3834100, "moldaje": 3195360, "total": 7029460 }
}
```

## Asistente con IA

```
Texto o foto ──► Validación ──► Proveedor (Gemini / Claude / OpenAI-compatible / reglas) ──► Propuesta validada
                 (tamaño, tipo                    salida estructurada                       │
                  real, EXIF)                       (JSON Schema)                   el usuario revisa
                                                                                          ▼
                                                     POST /api/obras/{id}/elementos-lote/ (todo o nada)
```

| Endpoint | Descripción |
|----------|-------------|
| `GET /api/asistente/estado/` | Proveedor activo y si acepta imágenes |
| `POST /api/asistente/interpretar/` | Texto y/o imagen → propuesta (no guarda nada) |
| `POST /api/obras/{id}/elementos-lote/` | Confirma la propuesta: crea hasta 50 elementos en una transacción |

**Proveedores intercambiables** (patrón Adapter, variable `LLM_PROVIDER`):

- `gemini` (por defecto): Google Gemini por su endpoint compatible con OpenAI, modelo `gemini-3.6-flash`. Tiene **plan gratuito**, pero en ese plan Google puede usar y revisar los datos enviados: úsalo solo con datos de prueba.
- `claude`: Anthropic, modelo por defecto `claude-haiku-5-5` (rápido, económico y con visión).
- `openai`: OpenAI o cualquier API compatible (DeepSeek, Qwen, Groq...) con `OPENAI_BASE_URL` y `LLM_MODEL`.
- `reglas`: intérprete local sin IA. Es el respaldo automático cuando no hay clave y la línea base de las evaluaciones.

### Seguridad (OWASP Top 10 para aplicaciones LLM, 2026)

| Riesgo | Medida |
|--------|--------|
| Inyección de prompt | Instrucciones de sistema separadas; la entrada del usuario va delimitada y se trata como dato; se eliminan intentos de cerrar el delimitador |
| Agencia excesiva | El modelo **no tiene permisos de escritura**: solo propone. Guardar exige la confirmación del usuario |
| Manejo inseguro de la salida | Salida estructurada con JSON Schema y **validación en el servidor** con Pydantic (tipos, rangos, máximo 50 elementos) |
| Divulgación de información sensible | Las claves viven solo en el servidor; las imágenes se re-codifican (se elimina EXIF/GPS); la auditoría no guarda textos ni imágenes |
| Consumo sin límite | Límite por usuario (20/hora), tope diario global y por usuario, máximo 2.000 caracteres y 5 MB por imagen, timeouts y reintentos acotados |

### Evaluaciones

`asistente/evals/casos.json` contiene 30 descripciones reales de obra: casos básicos, varios elementos, unidades mixtas, lenguaje coloquial, un intento de inyección y un texto sin elementos.

```bash
python manage.py evaluar_asistente --proveedor reglas   # línea base local
python manage.py evaluar_asistente                       # proveedor configurado (Gemini/Claude/OpenAI)
```

| Proveedor | Exactitud por caso | Precisión | Recall |
|-----------|-------------------|-----------|--------|
| Reglas (sin IA) | 83% | 97% | 85% |

CI exige que el intérprete local no baje del 80%. Los casos que fallan las reglas son de lenguaje natural ("dos cuarenta de alto", "siete y medio por cinco"), justo donde aporta el modelo de lenguaje.

## Servidor MCP

El paquete `mcp_server/` expone la API como herramientas del [Model Context Protocol](https://modelcontextprotocol.io):

| Herramienta | Tipo |
|-------------|------|
| `listar_obras`, `resumen_obra`, `calcular_elemento`, `interpretar_descripcion` | Solo lectura |
| `crear_obra`, `agregar_elementos` | Escritura (sin borrado; el cliente pide confirmación) |

En Windows, `configurar_mcp_claude.bat` lo registra en Claude Desktop (con respaldo de la configuración). Después puedes pedirle a Claude: *"lista mis obras"* o *"agrega a la obra 1 un muro de 6 por 2,40 de 20"*.

## Despliegue en Render

El archivo `render.yaml` deja el servicio listo para [Render](https://render.com):

1. En Render: **New → Blueprint** y elegir este repositorio.
2. Render instala dependencias, genera una `SECRET_KEY` segura y levanta la API con Gunicorn.
3. Variables relevantes: `DEBUG=False`, `CORS_ALLOWED_ORIGINS` (dominios del frontend que pueden consumir la API), `LLM_PROVIDER` y `GEMINI_API_KEY` (se ingresa a mano en Render, nunca en el repositorio).

> En el plan gratuito la base SQLite se reinicia con cada despliegue y se recargan los datos demo. Para datos permanentes basta con definir `DATABASE_URL` apuntando a un PostgreSQL.

## Tests

```bash
python manage.py test
```

Cubren las fórmulas de cubicación (verificadas a mano), la autenticación, que un usuario no pueda ver ni modificar obras ajenas, las validaciones de medidas, el presupuesto, el asistente (proveedores simulados, seguridad de entradas, límites de costo, auditoría, confirmación en lote) y el servidor MCP (con una API simulada).

## Estructura

```
api-cubicacion-moldajes/
├── config/                 # Configuración de Django (settings, urls)
├── cubicacion/
│   ├── calculos.py         # Fórmulas de volumen y moldaje (lógica pura, sin Django)
│   ├── models.py           # Obra y Elemento
│   ├── serializers.py
│   ├── views.py            # ViewSets y endpoint de cálculo rápido
│   ├── management/commands/cargar_demo.py
│   └── tests/
├── asistente/
│   ├── proveedores/        # Adaptadores: claude, openai_compat, reglas (+ fábrica)
│   ├── evals/              # 30 casos de obra + evaluador (exactitud, precisión, recall)
│   ├── esquemas.py         # Contrato de salida (Pydantic)
│   ├── prompts.py          # Instrucciones del sistema
│   ├── seguridad.py        # Validación de texto e imágenes
│   └── servicio.py         # Caso de uso: límites, proveedor y auditoría
├── mcp_server/             # Servidor MCP (herramientas sobre la API)
├── scripts/generar_env.py
├── .github/workflows/tests.yml
└── *.bat                   # Scripts de instalación y ejecución para Windows
```

## Próximas mejoras

- [x] Despliegue en la nube (Render)
- [ ] Base de datos PostgreSQL permanente
- [ ] Pilares circulares y losas con vanos
- [x] Asistente con IA (texto y fotos de planos) y servidor MCP
- [ ] Cuantía de acero (kg) por elemento
- [ ] Exportar resumen a PDF y Excel

## Autor

**Jairo Contreras**: estudiante de Analista Programador (INACAP Temuco), con experiencia como maestro y supervisor de moldajes en edificación.

GitHub: [@THEAce-17](https://github.com/THEAce-17)

## Licencia

MIT. Ver [LICENSE](LICENSE).
