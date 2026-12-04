"""Punto de entrada del API.

Crea la aplicación FastAPI, configura el logging, carga el modelo al
iniciar y registra las rutas definidas en ``app/api/routes``.

Ejecución local (desde la raíz del repositorio)::

    uvicorn app.main:app --reload
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import predict, saludar
from app.core.config import API_DESCRIPCION, API_NOMBRE, API_VERSION
from app.core.logging import configurar_logger
from app.services.predictor import cargar_modelo


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Configura el logging y carga el modelo una sola vez al iniciar.

    Args:
        app: Aplicación FastAPI.

    Yields:
        Control a la aplicación mientras está en ejecución.
    """
    logger = configurar_logger()
    cargar_modelo()
    logger.info("API iniciado | modelo cargado")
    yield
    logger.info("API detenido")


app = FastAPI(
    title=API_NOMBRE,
    description=API_DESCRIPCION,
    version=API_VERSION,
    lifespan=lifespan,
)

app.include_router(saludar.router)
app.include_router(predict.router)
