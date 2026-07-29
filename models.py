from pydantic import BaseModel
from typing import Optional

class Producto(BaseModel):
    referencia: str
    nombre: str
    precio_cop: float
    precio_usd: Optional[float] = None
    estado: bool = True