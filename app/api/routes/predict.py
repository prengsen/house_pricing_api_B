"""Rutas de predicción.

``POST /predict_one_row``: recibe una casa en JSON (columnas crudas de
``train.csv``) y devuelve el ``SalePrice`` predicho, un identificador
único de la solicitud y la fecha y hora en que se solicitó.

``POST /predict_multiple_rows``: recibe un arreglo JSON de casas y
devuelve, en el mismo orden, el resultado de cada una. Las casas
inválidas se reportan por fila sin detener la predicción de las demás.
"""

from datetime import datetime
import logging
import math
from typing import Annotated, Any
import uuid

from fastapi import APIRouter, Body, HTTPException, status
from pydantic import ValidationError

from app.core.config import (
    COLUMNA_PREDICCION,
    FORMATO_FECHA_HORA,
    MAX_FILAS_LOTE,
)
from app.core.logging import configurar_logger
from app.schemas.prediction import (
    EJEMPLO_CASA,
    CasaEntrada,
    PrediccionFilaRespuesta,
    PrediccionRespuesta,
)
from app.services.predictor import ErrorValidacionEntrada, predecir

router = APIRouter(tags=["predicción"])


def _ejemplo_lote() -> list[dict[str, Any]]:
    """Construye un lote de ejemplo para Swagger: una casa válida y una
    a la que le falta una columna obligatoria."""
    invalida = {k: v for k, v in EJEMPLO_CASA.items() if k != "GrLivArea"}
    invalida["Id"] = 2
    return [EJEMPLO_CASA, invalida]


def _describir_error(error: ValidationError) -> str:
    """Resume los errores de validación de Pydantic en una línea.

    Args:
        error: Error de validación de una casa.

    Returns:
        Errores con el formato ``campo: mensaje``, separados por ``;``.
    """
    return "; ".join(
        f"{'.'.join(map(str, e['loc'])) or 'casa'}: {e['msg']}"
        for e in error.errors()
    )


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


@router.post(
    "/predict_multiple_rows",
    response_model=list[PrediccionFilaRespuesta],
)
def predict_multiple_rows(
    casas: Annotated[
        list[Any],
        Body(
            min_length=1,
            max_length=MAX_FILAS_LOTE,
            description=(
                "Arreglo JSON de casas (de 1 a "
                f"{MAX_FILAS_LOTE:,}), cada una con el mismo formato "
                "que en /predict_one_row."
            ),
            openapi_examples={
                "lote": {
                    "summary": "Una casa válida y una inválida",
                    "value": _ejemplo_lote(),
                },
            },
        ),
    ],
) -> list[PrediccionFilaRespuesta]:
    """Predice el precio de venta de varias casas en una solicitud.

    Cada casa se valida por separado con el esquema de
    ``/predict_one_row``. Las válidas se predicen juntas; las inválidas
    se devuelven con ``SalePrice`` nulo y la descripción del error.

    Args:
        casas: Arreglo de casas con las columnas crudas de
            ``train.csv``.

    Returns:
        Un resultado por casa, en el mismo orden de la entrada, con su
        ``uuid``, ``SalePrice``, ``timestamp`` y ``error``.

    Raises:
        HTTPException: 422 si el lote completo no es válido para el
            modelo (el tamaño del lote lo valida FastAPI antes).
    """
    timestamp = datetime.now().strftime(FORMATO_FECHA_HORA)
    id_lote = str(uuid.uuid4())
    logger = configurar_logger()
    logger.info(
        "[%s] Lote recibido | casas: %d", id_lote, len(casas)
    )

    resultados = [
        PrediccionFilaRespuesta(
            uuid=str(uuid.uuid4()), SalePrice=None, timestamp=timestamp
        )
        for _ in casas
    ]

    # Validación por fila: los errores no detienen el lote
    filas_validas: list[dict[str, Any]] = []
    posiciones_validas: list[int] = []
    for posicion, casa in enumerate(casas):
        try:
            validada = CasaEntrada.model_validate(casa)
        except ValidationError as error:
            resultados[posicion].error = _describir_error(error)
            continue
        filas_validas.append(validada.model_dump(by_alias=True))
        posiciones_validas.append(posicion)

    if filas_validas:
        try:
            resultado = predecir(filas_validas, id_solicitud=id_lote)
        except ErrorValidacionEntrada as error:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(error),
            ) from error

        precios = resultado[COLUMNA_PREDICCION].to_numpy(dtype=float)
        for posicion, precio in zip(posiciones_validas, precios):
            if math.isfinite(precio):
                resultados[posicion].SalePrice = round(float(precio), 2)
            else:
                resultados[posicion].error = (
                    "El modelo generó un valor no válido."
                )

    _registrar_resultados(logger, id_lote, resultados)
    return resultados


def _registrar_resultados(
    logger: logging.Logger,
    id_lote: str,
    resultados: list[PrediccionFilaRespuesta],
) -> None:
    """Registra en el log el resultado de cada fila del lote.

    Args:
        logger: Logger del API.
        id_lote: Identificador del lote.
        resultados: Resultados por fila, en el orden de la entrada.
    """
    n_errores = 0
    for posicion, fila in enumerate(resultados):
        if fila.error is None:
            logger.info(
                "[%s] Fila %d | uuid: %s | SalePrice: %.2f",
                id_lote,
                posicion,
                fila.uuid,
                fila.SalePrice,
            )
        else:
            n_errores += 1
            logger.warning(
                "[%s] Fila %d rechazada | uuid: %s | %s",
                id_lote,
                posicion,
                fila.uuid,
                fila.error,
            )
    logger.info(
        "[%s] Lote terminado | casas: %d | predichas: %d | con error: %d",
        id_lote,
        len(resultados),
        len(resultados) - n_errores,
        n_errores,
    )
