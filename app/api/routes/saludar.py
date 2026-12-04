"""Ruta de ejemplo para saludar.

``POST /saludar``: recibe un nombre en el body (llave ``name``) y
devuelve un saludo junto con la fecha y hora del servidor.
"""

from datetime import datetime

from fastapi import APIRouter

from app.schemas.saludo import SaludoPeticion, SaludoRespuesta

FORMATO_FECHA_HORA = "%Y-%m-%d %H:%M:%S"

router = APIRouter(tags=["ejemplo"])

@router.post("/saludar", response_model=SaludoRespuesta)
def saludar(peticion: SaludoPeticion) -> SaludoRespuesta:
    """Devuelve un saludo personalizado con estampa de tiempo.

    Args:
        peticion: Cuerpo de la petición con el nombre a saludar.

    Returns:
        Saludo con el nombre y la fecha y hora local del servidor.
    """
    return SaludoRespuesta(
        message=f"Hola {peticion.name}, un saludo",
        timestamp=datetime.now().strftime(FORMATO_FECHA_HORA),
    )
