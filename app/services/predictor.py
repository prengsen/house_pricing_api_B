"""Servicio de predicción del precio de venta de casas.

Carga el modelo ganador (``models/modelo_ganador.joblib``) una sola
vez, valida los datos de entrada, genera las predicciones y evalúa su
coherencia. Lógica portada de
``house_pricing/modeling/predict.py`` del proyecto de investigación.

Controles de calidad entre la entrada y la salida:

* Errores de estructura (detienen la ejecución con
  :class:`ErrorValidacionEntrada`): entrada vacía, columnas requeridas
  faltantes o valores no numéricos en columnas numéricas.
* Advertencias (se registran y la ejecución continúa): columnas
  desconocidas, valores faltantes que serán imputados y categorías no
  vistas durante el entrenamiento.
* Coherencia de la salida: cada predicción debe ser finita y estar en el
  rango de ``SalePrice`` de ``train.csv``.
"""

from functools import lru_cache
import logging
from pathlib import Path
import time
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor

from app.core.config import (
    COLUMNA_COHERENTE,
    COLUMNA_ID,
    COLUMNA_PREDICCION,
    MODEL_FEATURES,
    MODEL_PATH,
    PRECIO_MAXIMO,
    PRECIO_MINIMO,
)
from app.core.logging import configurar_logger


class ErrorValidacionEntrada(ValueError):
    """Error de estructura en los datos de entrada."""


@lru_cache(maxsize=1)
def cargar_modelo(
    model_path: Path = MODEL_PATH,
) -> TransformedTargetRegressor:
    """Carga el pipeline completo del modelo ganador.

    El resultado se guarda en caché para no leer el archivo en cada
    predicción.

    Args:
        model_path: Ruta del archivo ``.joblib`` del modelo.

    Returns:
        Pipeline ajustado que recibe datos crudos y devuelve dólares.

    Raises:
        FileNotFoundError: Si el archivo del modelo no existe.
    """
    if not model_path.exists():
        raise FileNotFoundError(f"No existe el modelo: {model_path}")
    return joblib.load(model_path)


def _columnas_numericas(modelo: TransformedTargetRegressor) -> list[str]:
    """Obtiene las features numéricas a partir de los imputadores."""
    fe = modelo.regressor_.named_steps["fe"]
    return (
        list(fe.named_steps["imputar_mediana"].variables_)
        + list(fe.named_steps["imputar_aleatorio"].variables_)
    )


def _categorias_conocidas(
    modelo: TransformedTargetRegressor,
) -> dict[str, set[str]]:
    """Obtiene las categorías vistas en entrenamiento por cada encoder."""
    fe = modelo.regressor_.named_steps["fe"]
    ordinal = fe.named_steps["codificar_ordinales"]
    categorias = {
        variable: set(cats)
        for variable, cats in zip(
            ordinal.variables_, ordinal.transformer_.categories_
        )
    }
    onehot = fe.named_steps["codificar_nominales"]
    categorias.update({
        variable: set(cats)
        for variable, cats in onehot.encoder_dict_.items()
    })
    return categorias


def _features_usadas(
    modelo: TransformedTargetRegressor, features: list[str]
) -> list[str]:
    """Excluye las features que el pipeline descarta por faltantes."""
    fe = modelo.regressor_.named_steps["fe"]
    descartadas = fe.named_steps["descartar_faltantes"].features_to_drop
    return [c for c in features if c not in descartadas]


def preparar_entrada(
    datos: pd.DataFrame | list[dict[str, Any]],
    modelo: TransformedTargetRegressor,
    features: list[str],
    logger: logging.Logger | logging.LoggerAdapter,
) -> tuple[pd.DataFrame, pd.Index]:
    """Valida los datos de entrada y los deja con el formato del pipeline.

    Args:
        datos: Observaciones crudas, como DataFrame o lista de dicts con
            los nombres de columna de ``train.csv``. Puede incluir ``Id``
            como columna o como índice.
        modelo: Pipeline ajustado del modelo ganador.
        features: Features del modelo (``MODEL_FEATURES``). Las que el
            pipeline descarta por exceso de faltantes no son requeridas.
        logger: Logger donde registrar las advertencias.

    Returns:
        Tupla ``(X, ids)``: DataFrame con las columnas exactas con las que
        se entrenó el pipeline, e identificadores de cada fila.

    Raises:
        ErrorValidacionEntrada: Si la entrada está vacía, le faltan
            columnas requeridas o tiene valores no numéricos en columnas
            numéricas.
    """
    if isinstance(datos, pd.DataFrame):
        df = datos.copy()
    elif isinstance(datos, list) and all(isinstance(d, dict) for d in datos):
        df = pd.DataFrame(datos)
    else:
        raise ErrorValidacionEntrada(
            "La entrada debe ser un DataFrame o una lista de diccionarios."
        )

    if df.empty:
        raise ErrorValidacionEntrada("La entrada no contiene observaciones.")

    if COLUMNA_ID in df.columns:
        df = df.set_index(COLUMNA_ID)
    elif df.index.name != COLUMNA_ID:
        df.index = pd.RangeIndex(len(df), name=COLUMNA_ID)
    ids = df.index

    features = _features_usadas(modelo, features)
    faltantes = [c for c in features if c not in df.columns]
    if faltantes:
        raise ErrorValidacionEntrada(
            f"Faltan columnas requeridas: {faltantes}"
        )

    columnas_modelo = list(modelo.regressor_.feature_names_in_)
    desconocidas = [c for c in df.columns if c not in columnas_modelo]
    if desconocidas:
        logger.warning("Columnas desconocidas ignoradas: %s", desconocidas)

    for columna in _columnas_numericas(modelo):
        convertida = pd.to_numeric(df[columna], errors="coerce")
        invalidos = convertida.isna() & df[columna].notna()
        if invalidos.any():
            raise ErrorValidacionEntrada(
                f"Valores no numéricos en '{columna}' para los Id "
                f"{ids[invalidos.to_numpy()].tolist()}"
            )
        df[columna] = convertida

    valores_faltantes = df[features].isna().sum()
    valores_faltantes = valores_faltantes[valores_faltantes > 0]
    if not valores_faltantes.empty:
        logger.warning(
            "Valores faltantes que serán imputados: %s",
            valores_faltantes.to_dict(),
        )

    for variable, conocidas in _categorias_conocidas(modelo).items():
        no_vistas = set(df[variable].dropna()) - conocidas
        if no_vistas:
            logger.warning(
                "Categorías no vistas en entrenamiento en '%s': %s",
                variable,
                sorted(map(str, no_vistas)),
            )

    # Las columnas crudas no usadas por el modelo se completan con nulos:
    # el primer paso del pipeline las descarta.
    return df.reindex(columns=columnas_modelo), ids


def evaluar_coherencia(predicciones: np.ndarray) -> np.ndarray:
    """Indica qué predicciones son coherentes.

    Una predicción es coherente si es finita y está dentro del rango de
    ``SalePrice`` observado en ``train.csv``.

    Args:
        predicciones: Precios predichos en dólares.

    Returns:
        Arreglo booleano, ``True`` en las predicciones coherentes.
    """
    return (
        np.isfinite(predicciones)
        & (predicciones >= PRECIO_MINIMO)
        & (predicciones <= PRECIO_MAXIMO)
    )


def predecir(
    datos: pd.DataFrame | list[dict[str, Any]],
    id_solicitud: str = "-",
    modelo: TransformedTargetRegressor | None = None,
    logger: logging.Logger | None = None,
) -> pd.DataFrame:
    """Genera predicciones de ``SalePrice`` a partir de datos crudos.

    A diferencia de la versión de investigación, las predicciones
    incoherentes no se anulan: se devuelven con ``es_coherente=False``
    para que la capa del API decida qué responder.

    Args:
        datos: Observaciones crudas, como DataFrame o lista de dicts con
            los nombres de columna de ``train.csv`` (``Id`` opcional).
        id_solicitud: Identificador de la solicitud, para rastrearla en
            el log.
        modelo: Pipeline del modelo ganador. Si es ``None`` se usa el
            cargado en caché desde :data:`MODEL_PATH`.
        logger: Logger a utilizar. Si es ``None`` se usa el del API.

    Returns:
        DataFrame con una fila por observación de entrada, en el mismo
        orden, y las columnas ``Id``, ``SalePrice`` (dólares) y
        ``es_coherente``.

    Raises:
        ErrorValidacionEntrada: Si la entrada tiene errores de
            estructura.
        RuntimeError: Si el número de predicciones no coincide con el
            número de observaciones de entrada.
    """
    if logger is None:
        logger = configurar_logger()
    inicio = time.perf_counter()
    logger.info(
        "[%s] Inicio de predicción | filas recibidas: %d",
        id_solicitud,
        len(datos) if hasattr(datos, "__len__") else -1,
    )

    try:
        if modelo is None:
            modelo = cargar_modelo()
        # Prefija el id de la solicitud a las advertencias de validación
        log_solicitud = logging.LoggerAdapter(
            logger, {"id_solicitud": id_solicitud}
        )
        log_solicitud.process = lambda msg, kwargs: (
            f"[{id_solicitud}] {msg}",
            kwargs,
        )
        X, ids = preparar_entrada(
            datos, modelo, MODEL_FEATURES, log_solicitud
        )
    except (ErrorValidacionEntrada, FileNotFoundError) as error:
        logger.error("[%s] Entrada rechazada: %s", id_solicitud, error)
        raise

    try:
        predicciones = np.asarray(modelo.predict(X), dtype=float)
    except Exception:
        logger.exception(
            "[%s] Error del modelo al generar las predicciones",
            id_solicitud,
        )
        raise

    if len(predicciones) != len(X):
        mensaje = (
            f"Se recibieron {len(X)} filas pero se generaron "
            f"{len(predicciones)} predicciones"
        )
        logger.error("[%s] %s", id_solicitud, mensaje)
        raise RuntimeError(mensaje)

    coherentes = evaluar_coherencia(predicciones)
    resultado = pd.DataFrame({
        COLUMNA_ID: ids,
        COLUMNA_PREDICCION: predicciones,
        COLUMNA_COHERENTE: coherentes,
    })

    n_incoherentes = int((~coherentes).sum())
    if n_incoherentes:
        logger.warning(
            "[%s] Predicciones incoherentes (fuera de [%.0f, %.0f] o no "
            "finitas) para los Id %s: %s",
            id_solicitud,
            PRECIO_MINIMO,
            PRECIO_MAXIMO,
            ids[~coherentes].tolist(),
            predicciones[~coherentes].round(2).tolist(),
        )

    logger.info(
        "[%s] Fin de predicción | filas recibidas: %d | coherentes: %d | "
        "incoherentes: %d | duración: %.3f s",
        id_solicitud,
        len(X),
        len(X) - n_incoherentes,
        n_incoherentes,
        time.perf_counter() - inicio,
    )
    return resultado
