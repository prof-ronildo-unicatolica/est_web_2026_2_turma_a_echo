import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.deps import SessaoDep, get_current_admin
from app.schemas.quarto import (
    QuartoCreateSchema,
    QuartoResponseSchema,
    QuartoUpdateSchema,
)
from app.services.excecoes import (
    HotelNaoEncontradoError,
    NumeroQuartoJaExisteError,
    QuartoNaoEncontradoError,
)
from app.services.quarto_service import QuartoService

router = APIRouter(prefix="/quartos", tags=["Quartos"])

SOMENTE_ADMIN = [Depends(get_current_admin)]
ERROS_DE_DOMINIO = (
    HotelNaoEncontradoError,
    QuartoNaoEncontradoError,
    NumeroQuartoJaExisteError,
)
RESPOSTA_NAO_ENCONTRADO = {404: {"description": "Hotel ou quarto não encontrado"}}
RESPOSTAS_ADMIN = {
    401: {"description": "Token inválido ou expirado"},
    403: {"description": "Token ausente ou usuário sem perfil de administrador"},
}
RESPOSTA_CONFLITO = {409: {"description": "Número de quarto duplicado no hotel"}}


def _erro_http(exc: Exception) -> HTTPException:
    codigo = (
        status.HTTP_409_CONFLICT
        if isinstance(exc, NumeroQuartoJaExisteError)
        else status.HTTP_404_NOT_FOUND
    )
    return HTTPException(status_code=codigo, detail=str(exc))


@router.post(
    "",
    response_model=QuartoResponseSchema,
    status_code=status.HTTP_201_CREATED,
    dependencies=SOMENTE_ADMIN,
    responses={**RESPOSTA_NAO_ENCONTRADO, **RESPOSTAS_ADMIN, **RESPOSTA_CONFLITO},
)
def criar_quarto(payload: QuartoCreateSchema, db: SessaoDep):
    try:
        return QuartoService(db).criar(payload)
    except ERROS_DE_DOMINIO as exc:
        raise _erro_http(exc) from exc


@router.get(
    "", response_model=list[QuartoResponseSchema], responses=RESPOSTA_NAO_ENCONTRADO
)
def listar_quartos(db: SessaoDep, hotel_id: uuid.UUID | None = None):
    try:
        return QuartoService(db).listar(hotel_id=hotel_id)
    except HotelNaoEncontradoError as exc:
        raise _erro_http(exc) from exc


@router.get(
    "/{quarto_id}",
    response_model=QuartoResponseSchema,
    responses=RESPOSTA_NAO_ENCONTRADO,
)
def buscar_quarto(quarto_id: uuid.UUID, db: SessaoDep):
    try:
        return QuartoService(db).buscar_por_id(quarto_id)
    except QuartoNaoEncontradoError as exc:
        raise _erro_http(exc) from exc


@router.put(
    "/{quarto_id}",
    response_model=QuartoResponseSchema,
    dependencies=SOMENTE_ADMIN,
    responses={**RESPOSTA_NAO_ENCONTRADO, **RESPOSTAS_ADMIN, **RESPOSTA_CONFLITO},
)
def atualizar_quarto(quarto_id: uuid.UUID, payload: QuartoUpdateSchema, db: SessaoDep):
    try:
        return QuartoService(db).atualizar(quarto_id, payload)
    except ERROS_DE_DOMINIO as exc:
        raise _erro_http(exc) from exc


@router.delete(
    "/{quarto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    dependencies=SOMENTE_ADMIN,
    responses={**RESPOSTA_NAO_ENCONTRADO, **RESPOSTAS_ADMIN},
)
def excluir_quarto(quarto_id: uuid.UUID, db: SessaoDep) -> Response:
    try:
        QuartoService(db).excluir(quarto_id)
    except QuartoNaoEncontradoError as exc:
        raise _erro_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
