"""Esquemas Pydantic de las peticiones y respuestas de predicción.

La entrada replica las 79 columnas crudas de ``train.csv`` (sin
``SalePrice``), con los mismos nombres. Las 29 columnas que usa el
modelo son obligatorias (pueden ir en ``null`` y el pipeline las
imputa); las demás son opcionales y el pipeline las descarta.
"""

from pydantic import BaseModel, ConfigDict, Field

EJEMPLO_CASA = {
    "Id": 1,
    "MSSubClass": 60,
    "MSZoning": "RL",
    "LotFrontage": 65.0,
    "LotArea": 8450,
    "Street": "Pave",
    "Alley": None,
    "LotShape": "Reg",
    "LandContour": "Lvl",
    "Utilities": "AllPub",
    "LotConfig": "Inside",
    "LandSlope": "Gtl",
    "Neighborhood": "CollgCr",
    "Condition1": "Norm",
    "Condition2": "Norm",
    "BldgType": "1Fam",
    "HouseStyle": "2Story",
    "OverallQual": 7,
    "OverallCond": 5,
    "YearBuilt": 2003,
    "YearRemodAdd": 2003,
    "RoofStyle": "Gable",
    "RoofMatl": "CompShg",
    "Exterior1st": "VinylSd",
    "Exterior2nd": "VinylSd",
    "MasVnrType": "BrkFace",
    "MasVnrArea": 196.0,
    "ExterQual": "Gd",
    "ExterCond": "TA",
    "Foundation": "PConc",
    "BsmtQual": "Gd",
    "BsmtCond": "TA",
    "BsmtExposure": "No",
    "BsmtFinType1": "GLQ",
    "BsmtFinSF1": 706,
    "BsmtFinType2": "Unf",
    "BsmtFinSF2": 0,
    "BsmtUnfSF": 150,
    "TotalBsmtSF": 856,
    "Heating": "GasA",
    "HeatingQC": "Ex",
    "CentralAir": "Y",
    "Electrical": "SBrkr",
    "1stFlrSF": 856,
    "2ndFlrSF": 854,
    "LowQualFinSF": 0,
    "GrLivArea": 1710,
    "BsmtFullBath": 1,
    "BsmtHalfBath": 0,
    "FullBath": 2,
    "HalfBath": 1,
    "BedroomAbvGr": 3,
    "KitchenAbvGr": 1,
    "KitchenQual": "Gd",
    "TotRmsAbvGrd": 8,
    "Functional": "Typ",
    "Fireplaces": 0,
    "FireplaceQu": None,
    "GarageType": "Attchd",
    "GarageYrBlt": 2003,
    "GarageFinish": "RFn",
    "GarageCars": 2,
    "GarageArea": 548,
    "GarageQual": "TA",
    "GarageCond": "TA",
    "PavedDrive": "Y",
    "WoodDeckSF": 0,
    "OpenPorchSF": 61,
    "EnclosedPorch": 0,
    "3SsnPorch": 0,
    "ScreenPorch": 0,
    "PoolArea": 0,
    "PoolQC": None,
    "Fence": None,
    "MiscFeature": None,
    "MiscVal": 0,
    "MoSold": 2,
    "YrSold": 2008,
    "SaleType": "WD",
    "SaleCondition": "Normal",
}


class CasaEntrada(BaseModel):
    """Una casa con las columnas crudas de ``train.csv``.

    Los campos sin valor por defecto son las features del modelo:
    deben venir en el JSON, aunque sea con ``null``. Los nombres que
    empiezan con número (``1stFlrSF``, ``2ndFlrSF``, ``3SsnPorch``) se
    reciben con ese nombre gracias a un alias.
    """

    model_config = ConfigDict(
        extra="allow",
        json_schema_extra={"examples": [EJEMPLO_CASA]},
    )

    Id: int | None = Field(None, description="Identificador opcional.")

    # --- Features del modelo (obligatorias, admiten null) ---
    # Continuas
    GrLivArea: float | None
    GarageArea: float | None
    TotalBsmtSF: float | None
    FirstFlrSF: float | None = Field(alias="1stFlrSF")
    YearBuilt: int | None
    YearRemodAdd: int | None
    GarageYrBlt: int | None
    MasVnrArea: float | None
    BsmtFinSF1: float | None
    LotFrontage: float | None
    # Discretas
    OverallQual: int | None
    GarageCars: int | None
    FullBath: int | None
    TotRmsAbvGrd: int | None
    Fireplaces: int | None
    HalfBath: int | None
    BsmtFullBath: int | None
    BedroomAbvGr: int | None
    KitchenAbvGr: int | None
    MSSubClass: int | None
    # Categóricas
    Neighborhood: str | None
    ExterQual: str | None
    BsmtQual: str | None
    KitchenQual: str | None
    GarageFinish: str | None
    Foundation: str | None
    GarageType: str | None
    BsmtFinType1: str | None
    HeatingQC: str | None

    # --- Columnas que el modelo no usa (opcionales) ---
    MSZoning: str | None = None
    LotArea: float | None = None
    Street: str | None = None
    Alley: str | None = None
    LotShape: str | None = None
    LandContour: str | None = None
    Utilities: str | None = None
    LotConfig: str | None = None
    LandSlope: str | None = None
    Condition1: str | None = None
    Condition2: str | None = None
    BldgType: str | None = None
    HouseStyle: str | None = None
    OverallCond: int | None = None
    RoofStyle: str | None = None
    RoofMatl: str | None = None
    Exterior1st: str | None = None
    Exterior2nd: str | None = None
    MasVnrType: str | None = None
    ExterCond: str | None = None
    BsmtCond: str | None = None
    BsmtExposure: str | None = None
    BsmtFinType2: str | None = None
    BsmtFinSF2: float | None = None
    BsmtUnfSF: float | None = None
    Heating: str | None = None
    CentralAir: str | None = None
    Electrical: str | None = None
    SecondFlrSF: float | None = Field(None, alias="2ndFlrSF")
    LowQualFinSF: float | None = None
    BsmtHalfBath: int | None = None
    Functional: str | None = None
    FireplaceQu: str | None = Field(
        None, description="El pipeline la descarta (47% de faltantes)."
    )
    GarageQual: str | None = None
    GarageCond: str | None = None
    PavedDrive: str | None = None
    WoodDeckSF: float | None = None
    OpenPorchSF: float | None = None
    EnclosedPorch: float | None = None
    ThreeSsnPorch: float | None = Field(None, alias="3SsnPorch")
    ScreenPorch: float | None = None
    PoolArea: float | None = None
    PoolQC: str | None = None
    Fence: str | None = None
    MiscFeature: str | None = None
    MiscVal: float | None = None
    MoSold: int | None = None
    YrSold: int | None = None
    SaleType: str | None = None
    SaleCondition: str | None = None


class PrediccionRespuesta(BaseModel):
    """Respuesta de una predicción individual.

    Attributes:
        uuid: Identificador único de la solicitud (también en el log).
        SalePrice: Precio de venta predicho, en dólares.
        timestamp: Fecha y hora local en que se solicitó la predicción
            (``YYYY-MM-DD HH:MM:SS``).
    """

    uuid: str = Field(
        ..., examples=["3f2b8c1e-6d4a-4f7e-9b0a-1c2d3e4f5a6b"]
    )
    SalePrice: float = Field(..., examples=[208123.45])
    timestamp: str = Field(..., examples=["2026-11-26 20:10:00"])


class PrediccionFilaRespuesta(BaseModel):
    """Resultado de una casa dentro de una predicción por lote.

    Las filas se devuelven en el mismo orden en que se recibieron. Si
    la casa no es válida, ``SalePrice`` es ``null`` y ``error`` explica
    el motivo; las demás casas del lote se predicen igual.

    Attributes:
        uuid: Identificador único de la fila (también en el log).
        SalePrice: Precio de venta predicho, en dólares, o ``None`` si
            la fila tiene error.
        timestamp: Fecha y hora local en que se solicitó la predicción
            (``YYYY-MM-DD HH:MM:SS``); es la misma para todo el lote.
        error: Descripción del error de la fila, o ``None`` si se
            predijo correctamente.
    """

    uuid: str = Field(
        ..., examples=["3f2b8c1e-6d4a-4f7e-9b0a-1c2d3e4f5a6b"]
    )
    SalePrice: float | None = Field(..., examples=[208123.45])
    timestamp: str = Field(..., examples=["2026-12-03 18:00:00"])
    error: str | None = Field(None, examples=[None])
