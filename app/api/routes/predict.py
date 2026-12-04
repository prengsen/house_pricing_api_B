"""Rutas de predicción.

``POST /predict_one_row``: recibe una casa en JSON (columnas crudas de
``train.csv``) y devuelve el ``SalePrice`` predicho, un identificador
único de la solicitud y la fecha y hora en que se solicitó.
"""

from datetime import datetime
import math
import uuid

from fastapi import APIRouter, HTTPException, status

from app.core.config import COLUMNA_PREDICCION, FORMATO_FECHA_HORA
from app.schemas.prediction import CasaEntrada, PrediccionRespuesta
from app.services.predictor import ErrorValidacionEntrada, predecir

router = APIRouter(tags=["predicción"])


@router.post("/predict_one_row", response_model=PrediccionRespuesta)
def predict_one_row(casa: CasaEntrada) -> PrediccionRespuesta:
    """Predice el precio de venta de una sola casa.

    El pipeline del modelo filtra las columnas que necesita; las demás
    se descartan. Los valores faltantes de las features se imputan.

    Args:
        casa: Columnas crudas de la casa a predecir.

    Returns:
        Identificador de la solicitud, precio predicho en dólares y
        fecha y hora de la solicitud.

    Raises:
        HTTPException: 422 si la entrada no es válida para el modelo;
            500 si el modelo genera un valor no numérico o infinito.
    """
    timestamp = datetime.now().strftime(FORMATO_FECHA_HORA)
    id_solicitud = str(uuid.uuid4())

    fila = casa.model_dump(by_alias=True)
    try:
        resultado = predecir([fila], id_solicitud=id_solicitud)
    except ErrorValidacionEntrada as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error

    precio = float(resultado[COLUMNA_PREDICCION].iloc[0])
    if not math.isfinite(precio):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"El modelo generó un valor no válido ({id_solicitud}).",
        )

    return PrediccionRespuesta(
        uuid=id_solicitud,
        SalePrice=round(precio, 2),
        timestamp=timestamp,
    )
