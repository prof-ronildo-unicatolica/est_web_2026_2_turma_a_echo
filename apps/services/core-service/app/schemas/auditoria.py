from pydantic import BaseModel, Field


class AuditoriaRegistroSchema(BaseModel):
    id: str | None = Field(alias="_id")
    evento: str | None
    timestamp: str | None
    disciplina_id: str | None
    nome: str | None
    ano: int | None
    semestre: int | None
    professor_id: str | None


class AuditoriaPaginaSchema(BaseModel):
    registros: list[AuditoriaRegistroSchema]
    pagina: int
    limite: int
    total: int
    total_paginas: int
