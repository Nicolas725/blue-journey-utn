from typing import Annotated

from pydantic import Field

# Un texto que PostgreSQL puede guardar: sin el carácter nulo. Con un patrón, Pydantic también rechaza los sustitutos
# UTF-16 sueltos, que JSON puede escribir (`"\ud800"`) y no forman ningún carácter.
StorableText = Annotated[str, Field(pattern=r"^[^\x00]*$")]
