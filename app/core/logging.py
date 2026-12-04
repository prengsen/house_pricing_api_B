"""Configuración del logging del API.

Define el formato de los mensajes y el archivo donde se escriben
(``logs/api.log``). Cada línea lleva fecha, hora y nivel.
"""

import logging
from pathlib import Path

from app.core.config import LOG_PATH

LOGGER_NAME = "house_pricing_api"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def configurar_logger(log_path: Path = LOG_PATH) -> logging.Logger:
    """Configura el logger del API para escribir en un archivo.

    Todas las ejecuciones se agregan al mismo archivo. La función es
    idempotente: no duplica handlers si se llama varias veces con la
    misma ruta.

    Args:
        log_path: Ruta del archivo de log.

    Returns:
        Logger configurado.
    """
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)

    ruta = str(log_path.resolve())
    for handler in list(logger.handlers):
        if isinstance(handler, logging.FileHandler):
            if handler.baseFilename == ruta:
                return logger
            logger.removeHandler(handler)
            handler.close()

    file_handler = logging.FileHandler(ruta, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    logger.addHandler(file_handler)
    return logger
