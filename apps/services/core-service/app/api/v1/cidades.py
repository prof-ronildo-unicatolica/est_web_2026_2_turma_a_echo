from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.hotel import (
    CidadeComHoteisSchema,
    CidadeCreateSchema,
    CidadeResponseSchema,
)
from app.services.cidade_service import CidadeJaExisteError, CidadeService

router = APIRouter(prefix="/cidades", tags=["Cidades"])
SessaoDep = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=CidadeResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Cria uma cidade",
)
def criar_cidade(
    payload: CidadeCreateSchema,
    db: SessaoDep,
):
    service = CidadeService(db)

    try:
        return service.criar(nome=payload.nome)
    except CidadeJaExisteError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[CidadeComHoteisSchema],
    summary="Lista as cidades com seus hotéis",
)
def listar_cidades(db: SessaoDep):
    return CidadeService(db).listar_com_hoteis()