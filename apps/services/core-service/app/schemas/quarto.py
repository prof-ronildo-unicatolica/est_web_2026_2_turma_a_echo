import uuid
from decimal import Decimal
from typing import Annotated, TypeVar

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    WithJsonSchema,
    field_validator,
)
from pydantic.json_schema import SkipJsonSchema

SEM_CARACTERE_NULO = r"^[^\x00]*$"

NumeroQuarto = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=10, pattern=SEM_CARACTERE_NULO
    ),
]
TipoQuarto = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=50, pattern=SEM_CARACTERE_NULO
    ),
]


def rejeitar_preco_float(valor: object) -> object:
    # O parser JSON pode ter arredondado o valor antes de convertê-lo em Decimal.
    if isinstance(valor, float):
        raise ValueError("Informe o preço fracionário como texto decimal.")
    return valor


PrecoDiaria = Annotated[
    Decimal,
    Field(ge=0, allow_inf_nan=False, max_digits=10, decimal_places=2),
    BeforeValidator(rejeitar_preco_float),
    WithJsonSchema(
        {
            "anyOf": [
                {"type": "integer", "minimum": 0, "maximum": 99999999},
                {"type": "string"},
            ],
        },
        mode="validation",
    ),
]

MAX_INTEGER = 2**31 - 1
MaxAdultos = Annotated[int, Field(strict=True, ge=1, le=MAX_INTEGER)]
MaxCriancas = Annotated[int, Field(strict=True, ge=0, le=MAX_INTEGER)]

T = TypeVar("T")
CampoOmissivel = Annotated[
    T | SkipJsonSchema[None], Field(default_factory=lambda: None)
]


class QuartoBaseSchema(BaseModel):
    hotel_id: uuid.UUID
    numero: NumeroQuarto
    tipo: TipoQuarto
    preco_diaria: PrecoDiaria
    max_adultos: MaxAdultos
    max_criancas: MaxCriancas


class QuartoCreateSchema(QuartoBaseSchema):
    max_criancas: MaxCriancas = 0


class QuartoUpdateSchema(BaseModel):
    hotel_id: CampoOmissivel[uuid.UUID]
    numero: CampoOmissivel[NumeroQuarto]
    tipo: CampoOmissivel[TipoQuarto]
    preco_diaria: CampoOmissivel[PrecoDiaria]
    max_adultos: CampoOmissivel[MaxAdultos]
    max_criancas: CampoOmissivel[MaxCriancas]

    @field_validator("*", mode="before")
    @classmethod
    def rejeitar_nulo_explicito(cls, valor: object) -> object:
        if valor is None:
            raise ValueError("O campo informado não pode ser nulo.")
        return valor


class QuartoResponseSchema(QuartoBaseSchema):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
