"""Esquemas Pydantic de la ruta de ejemplo ``/saludar``."""

from pydantic import BaseModel, Field


class SaludoPeticion(BaseModel):
    """Cuerpo de la petición de ``POST /saludar``.

    Attributes:
        name: Nombre de la persona a saludar.
    """

    name: str = Field(
        ...,
        min_length=1,
        description="Nombre de la persona a saludar.",
        examples=["Ana"],
    )


class SaludoRespuesta(BaseModel):
    """Respuesta de ``POST /saludar``.

    Attributes:
        message: Saludo con el nombre recibido.
        timestamp: Fecha y hora local del servidor
            (``YYYY-MM-DD HH:MM:SS``).
    """

    message: str = Field(..., examples=["Hola Ana, un saludo"])
    timestamp: str = Field(..., examples=["2026-11-26 10:30:15"])
