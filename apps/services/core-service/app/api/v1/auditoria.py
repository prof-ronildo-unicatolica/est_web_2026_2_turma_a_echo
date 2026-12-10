from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from motor.motor_asyncio import AsyncIOMotorDatabase
from pydantic import AwareDatetime
from pymongo.errors import PyMongoError
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.api.deps import AdminDep
from app.core.database import get_mongo_db
from app.schemas.auditoria import AuditoriaPaginaSchema
from app.services.auditoria_service import AuditoriaService


class AuditoriaRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as exc:
                detalhe = [
                    {campo: erro[campo] for campo in ("loc", "msg", "type")}
                    for erro in exc.errors()
                ]
                return JSONResponse(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    content={"detail": detalhe},
                )

        return handle


router = APIRouter(
    prefix="/admin/auditoria", tags=["Auditoria"], route_class=AuditoriaRoute
)


@router.get(
    "",
    response_model=AuditoriaPaginaSchema,
    summary="Consulta os logs de auditoria",
    responses={
        status.HTTP_401_UNAUTHORIZED: {"description": "Token inválido ou expirado"},
        status.HTTP_403_FORBIDDEN: {
            "description": "Token ausente ou usuário sem perfil de administrador"
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "description": "Logs de auditoria temporariamente indisponíveis"
        },
    },
)
async def listar_logs(
    admin: AdminDep,
    mongo_db: Annotated[AsyncIOMotorDatabase, Depends(get_mongo_db)],
    pagina: Annotated[int, Query(ge=1)] = 1,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    evento: Annotated[str | None, Query(description="Nome exato do evento")] = None,
    data_inicio: Annotated[
        AwareDatetime | None, Query(description="Limite inicial inclusivo, com fuso")
    ] = None,
    data_fim: Annotated[
        AwareDatetime | None, Query(description="Limite final inclusivo, com fuso")
    ] = None,
) -> dict:
    try:
        return await AuditoriaService(mongo_db).listar_logs(
            pagina=pagina,
            limite=limite,
            evento=evento,
            data_inicio=data_inicio,
            data_fim=data_fim,
        )
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Parâmetros da consulta de auditoria inválidos.",
        ) from None
    except PyMongoError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Logs de auditoria temporariamente indisponíveis.",
        ) from None
