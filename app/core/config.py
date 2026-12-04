"""Parámetros de configuración del API.

Centraliza las rutas y constantes que usa el resto de la aplicación:
ruta del artefacto del modelo (``models/modelo_ganador.joblib``),
features requeridas, rango de precios coherentes, carpeta de logs y
metadatos del API (nombre, versión).
"""

from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = PROJ_ROOT / "models" / "modelo_ganador.joblib"
LOG_PATH = PROJ_ROOT / "logs" / "api.log"

API_NOMBRE = "House Pricing API"
API_DESCRIPCION = "API para predecir el precio de venta de casas."
API_VERSION = "0.1.0"

# Formato de las estampas de tiempo de las respuestas
FORMATO_FECHA_HORA = "%Y-%m-%d %H:%M:%S"

# Número máximo de casas por solicitud en /predict_multiple_rows
MAX_FILAS_LOTE = 1_000

# Features seleccionadas en el proyecto house_pricing
# (MODEL_FEATURES de ../house_pricing/pipeline_config.yaml).
MODEL_FEATURES = [
    # Continuas
    "GrLivArea",
    "GarageArea",
    "TotalBsmtSF",
    "1stFlrSF",
    "YearBuilt",
    "YearRemodAdd",
    "GarageYrBlt",
    "MasVnrArea",
    "BsmtFinSF1",
    "LotFrontage",
    # Discretas
    "OverallQual",
    "GarageCars",
    "FullBath",
    "TotRmsAbvGrd",
    "Fireplaces",
    "HalfBath",
    "BsmtFullBath",
    "BedroomAbvGr",
    "KitchenAbvGr",
    "MSSubClass",
    # Categóricas
    "Neighborhood",
    "ExterQual",
    "BsmtQual",
    "KitchenQual",
    "GarageFinish",
    "FireplaceQu",
    "Foundation",
    "GarageType",
    "BsmtFinType1",
    "HeatingQC",
]

# Rango de SalePrice observado en train.csv
PRECIO_MINIMO = 34_900.0
PRECIO_MAXIMO = 755_000.0

COLUMNA_ID = "Id"
COLUMNA_PREDICCION = "SalePrice"
COLUMNA_COHERENTE = "es_coherente"
