# house_pricing_api_B

API para generar predicciones en línea del precio de venta (`SalePrice`) de casas, a partir del modelo ganador entrenado en el proyecto de investigación [`house_pricing`](https://github.com/prengsen/house-pricing-pd-2026-b) (dataset de Kaggle *House Prices - Advanced Regression Techniques*).

> **Estado:** disponibles `POST /predict_one_row` (una casa), `POST /predict_multiple_rows` (lote) y `POST /saludar` (ejemplo). Pendiente: `GET /health`.

## Estructura

```
house_pricing_api_B/
├── app/
│   ├── main.py                 # Crea la app FastAPI, carga el modelo y registra las rutas
│   ├── core/
│   │   ├── config.py           # Rutas, constantes y metadatos del API
│   │   └── logging.py          # Formato y archivo de log
│   ├── api/
│   │   └── routes/
│   │       ├── health.py       # GET  /health  → estado del servicio (pendiente)
│   │       ├── predict.py      # POST /predict_one_row y /predict_multiple_rows
│   │       └── saludar.py      # POST /saludar → ruta de ejemplo
│   ├── schemas/
│   │   ├── prediction.py       # Esquemas Pydantic de la predicción
│   │   └── saludo.py           # Esquemas Pydantic de /saludar
│   └── services/
│       └── predictor.py        # Carga del modelo, validación, predicción y coherencia
├── models/                     # Artefacto del modelo (no se versiona en git)
├── logs/                       # api.log (no se versiona en git)
├── requirements.txt
└── README.md
```

Las responsabilidades están separadas en capas: **`api/`** solo maneja HTTP, **`schemas/`** define y valida los contratos de entrada/salida, **`services/`** contiene la lógica de predicción y **`core/`** la configuración transversal.

## Requisitos

- Conda con el entorno **`env_house_pricing`** (Python 3.11), el mismo del proyecto de investigación, que ya incluye scikit-learn, feature-engine, pandas y joblib en las versiones con las que se entrenó el modelo.
- Las dependencias propias del API (FastAPI, Uvicorn) están fijadas en `requirements.txt`.

```bash
conda activate env_house_pricing
pip install -r requirements.txt
```

## Modelo

El API usa el pipeline completo del modelo ganador (selección de features → feature engineering → modelo → reversión a dólares), que recibe las columnas crudas de `train.csv`/`test.csv` y devuelve el precio en dólares.

El archivo **no se versiona** en este repositorio. Para obtenerlo:

1. En el repositorio `house_pricing`, ejecutar los notebooks `2.0-pb-feature-engineering` y `3.0-pb-entrenamiento-modelos`, que generan `models/modelo_ganador.joblib`.
2. Copiarlo a la carpeta `models/` de este repositorio:

```bash
cp ../house_pricing/models/modelo_ganador.joblib models/
```

Las versiones de scikit-learn y feature-engine del entorno deben coincidir con las usadas al entrenar; por eso se reutiliza `env_house_pricing`.

## Ejecución

Desde la raíz del repositorio:

```bash
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Documentación interactiva (Swagger): http://127.0.0.1:8000/docs

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| `POST` | `/predict_one_row` | Predice el `SalePrice` de una casa |
| `POST` | `/saludar` | Ejemplo: devuelve un saludo con estampa de tiempo |
| `POST` | `/predict_multiple_rows` | Predice el `SalePrice` de un lote de 1 a 1,000 casas |
| `GET` | `/health` | *Pendiente.* Estado del servicio y si el modelo está cargado |

### `POST /predict_one_row`

Recibe **una casa** como objeto JSON plano con las columnas crudas de `train.csv` (mismos nombres, sin `SalePrice`; `Id` opcional):

- **Obligatorias (29):** las features del modelo. Deben venir en el JSON, aunque sea con `null` (el pipeline imputa los faltantes).
- **Opcionales (50):** el resto de columnas; el pipeline las descarta.

Ejemplo mínimo (primera casa de `train.csv`):

```json
{
  "Id": 1,
  "GrLivArea": 1710, "GarageArea": 548, "TotalBsmtSF": 856,
  "1stFlrSF": 856, "YearBuilt": 2003, "YearRemodAdd": 2003,
  "GarageYrBlt": 2003, "MasVnrArea": 196.0, "BsmtFinSF1": 706,
  "LotFrontage": 65.0, "OverallQual": 7, "GarageCars": 2,
  "FullBath": 2, "TotRmsAbvGrd": 8, "Fireplaces": 0, "HalfBath": 1,
  "BsmtFullBath": 1, "BedroomAbvGr": 3, "KitchenAbvGr": 1,
  "MSSubClass": 60, "Neighborhood": "CollgCr", "ExterQual": "Gd",
  "BsmtQual": "Gd", "KitchenQual": "Gd", "GarageFinish": "RFn",
  "Foundation": "PConc", "GarageType": "Attchd",
  "BsmtFinType1": "GLQ", "HeatingQC": "Ex"
}
```

El ejemplo completo con las 79 columnas está en Swagger (`/docs`).

Respuesta (`200`):

```json
{
  "uuid": "d52a0ebc-db86-4a21-85a2-a0028d111b5d",
  "SalePrice": 204288.41,
  "timestamp": "2026-11-26 20:10:36"
}
```

- `uuid`: identificador único de la solicitud; aparece en cada línea de `logs/api.log`.
- `timestamp`: fecha y hora local en que se solicitó la predicción.
- Errores: `422` si falta una columna obligatoria o una columna numérica trae texto; `500` si el modelo genera un valor no numérico o infinito.
- Se registran como advertencias en el log (sin rechazar la solicitud): columnas desconocidas, valores faltantes que se imputan, categorías no vistas en entrenamiento y predicciones fuera del rango de `train.csv` (\$34,900 – \$755,000).

### `POST /predict_multiple_rows`

Recibe un **arreglo JSON** (sin llave contenedora) de **1 a 1,000 casas**, cada una con el mismo formato que en `/predict_one_row`:

```json
[
  {"Id": 1461, "GrLivArea": 896, "OverallQual": 5, "...": "..."},
  {"Id": 1462, "GrLivArea": 1329, "OverallQual": 6, "...": "..."}
]
```

Devuelve una lista con **un resultado por casa, en el mismo orden de la entrada** (la posición indica a qué casa corresponde):

```json
[
  {"uuid": "915eb7ac-…", "SalePrice": 122554.27, "timestamp": "2026-12-03 18:51:49", "error": null},
  {"uuid": "e2d48442-…", "SalePrice": null, "timestamp": "2026-12-03 18:51:49", "error": "GrLivArea: Field required"}
]
```

- `uuid`: identificador único de cada fila; aparece en `logs/api.log`.
- `timestamp`: fecha y hora local de la solicitud (la misma para todo el lote).
- `error`: `null` si la casa se predijo; si no, el motivo (columna obligatoria faltante, texto en una numérica, elemento que no es un objeto, valor no válido del modelo) y `SalePrice` es `null`.
- **Las casas inválidas no detienen el lote:** las válidas se predicen igual y la respuesta es `200`.
- `422` para el lote completo si no es un arreglo, está vacío o tiene más de 1,000 casas.
- El log registra un uuid por lote, el resultado de cada fila y un resumen (casas, predichas, con error).

### `POST /saludar`

```json
{"name": "Ana"}
```

Respuesta: `{"message": "Hola Ana, un saludo", "timestamp": "2026-11-26 19:43:25"}`.
