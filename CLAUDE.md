# CLAUDE.md — house_pricing_api_B

API (FastAPI) para servir en línea el modelo ganador de predicción de precios de casas. Es un repositorio **independiente** del proyecto de investigación `house_pricing`, que vive en la carpeta hermana `../house_pricing` (GitHub: https://github.com/prengsen/house-pricing-pd-2026-b).

## Estado actual (2026-11-26)

- Estructura creada; los módulos `.py` solo tienen su docstring (sin lógica).
- `requirements.txt` vacío (solo comentarios).
- Git inicializado en `main`, remoto `origin` = https://github.com/prengsen/house_pricing_api_B (público, vacío). **Sin commits todavía.**
- **Siguiente paso:** implementar el API (config → servicio de predicción → esquemas → rutas → main), instalar `fastapi` y `uvicorn` y agregarlos a `requirements.txt`.

## Decisiones ya tomadas (no volver a preguntar)

| Tema | Decisión |
|---|---|
| Origen del modelo | Artefacto copiado: `models/modelo_ganador.joblib`, generado por el notebook `3.0-pb-entrenamiento-modelos` de `house_pricing` y copiado con `cp ../house_pricing/models/modelo_ganador.joblib models/`. **No se versiona** (`.gitignore`). No se usa MLflow ni el paquete `house_pricing` como dependencia. |
| Entorno | Conda **`env_house_pricing`** (Python 3.11), el mismo del proyecto de investigación, para que scikit-learn 1.9.1 y feature-engine 1.9.4 coincidan con las del entrenamiento. Toda librería nueva que se instale se agrega a `requirements.txt` con versión fija (`pkg==x.y.z`). |
| Alcance actual | Sin Docker, sin pruebas, sin CI (el usuario no los eligió por ahora). README con instrucciones. |
| Repositorio GitHub | Público, cuenta `prengsen`. |

## Estructura

```
app/
├── main.py                 # Crea la app FastAPI, carga el modelo al iniciar, registra rutas
├── core/config.py          # Rutas (modelo, logs), MODEL_FEATURES, rango de coherencia, metadatos
├── core/logging.py         # Formato y archivo de log en logs/
├── api/routes/health.py    # GET  /health  → servicio activo y modelo cargado
├── api/routes/predict.py   # POST /predict → lista de casas JSON → Id, SalePrice, es_coherente
├── schemas/prediction.py   # Pydantic: petición (casa + Id opcional, lista) y respuesta
└── services/predictor.py   # Carga única del modelo, validación, predicción, coherencia, logging
models/   logs/             # contenido ignorado por git (solo .gitkeep)
```

Ejecución prevista: `uvicorn app.main:app --reload` desde la raíz (Swagger en `/docs`).

## El modelo (`modelo_ganador.joblib`)

- Objeto: `TransformedTargetRegressor(func=log1p, inverse_func=expm1)` sobre `Pipeline(seleccion_features → fe → modelo)`. **Recibe las columnas crudas** de `train.csv`/`test.csv` (79 columnas, sin `SalePrice`) y **devuelve dólares**.
- `seleccion_features` (`DropFeatures` de feature-engine) fue ajustado con las 79 columnas crudas: la entrada debe reindexarse a `modelo.regressor_.feature_names_in_` (las columnas no usadas pueden ir con nulos; se descartan).
- Modelo actual: Gradient Boosting (lr 0.03, depth 3, 300 árboles), reentrenado con 1,458 casas. RMSE de validación $22,066 (NRMSE 5.30%).
- Features requeridas: las 30 de `MODEL_FEATURES` en `../house_pricing/pipeline_config.yaml`, **excepto `FireplaceQu`**, que el pipeline descarta (47% de faltantes).
- Coherencia de una predicción: finita y dentro del rango de `SalePrice` de train **[$34,900, $755,000]**.
- Pasos internos del FE (nombres usados para introspección): `descartar_faltantes`, `imputar_mediana`, `imputar_aleatorio`, `imputar_moda`, `codificar_ordinales`, `codificar_nominales`, `capping_iqr`, `yeo_johnson`, `escalado_estandar`.

**Implementación de referencia:** `../house_pricing/house_pricing/modeling/predict.py` ya resuelve la validación de entrada (`ErrorValidacionEntrada`: entrada vacía/tipo inválido, columnas faltantes, texto en numéricas), advertencias (columnas desconocidas, faltantes a imputar, categorías no vistas), coherencia, conteo de filas entrada/salida en el log y carga en caché. Portar esa lógica a `app/services/predictor.py` en lugar de reinventarla. En el API, `ErrorValidacionEntrada` debe responder **HTTP 422**.

## Convenciones del usuario

- Idioma: **español** (código, docstrings, mensajes, commits).
- Código: **PEP 8** (líneas ≤ 79), firmas con **tipos** en parámetros y retornos, docstrings estilo **Google**.
- **Preguntar antes de asumir** cualquier decisión de diseño ambigua (usar opciones concretas con una recomendada). El usuario lo pide explícitamente.
- Git:
  - Identidad local del repo: `prengsen <prengsen@galileo.edu>` (ya configurada; no tocar la global).
  - **Sin** línea `Co-Authored-By` en commits y **sin** "Generated with Claude Code" en PRs.
  - Proponer el mensaje de commit y **esperar aprobación** antes de hacerlo. Mensajes en español: título corto + viñetas.
  - **Push:** el git del sistema (2.23, `/usr/local/bin/git`) no tiene `git-credential-osxkeychain`, así que el token no se guarda y Claude no puede hacer push. El usuario corre `git push` en su propia terminal. **Nunca pedir el token por el chat.** `gh` sí tiene sesión activa con `prengsen` (sirve para crear repos/PRs).
- No usar SSH para GitHub.
