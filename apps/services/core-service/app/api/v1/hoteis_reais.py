from fastapi import APIRouter, HTTPException, Query

from app.integrations.geoapify import GeoapifyClient, GeoapifyError

router = APIRouter(
    prefix="/hoteis/reais",
    tags=["Hotéis Reais"],
)


@router.get(
    "",
    summary="Busca hotéis reais por cidade",
)
def listar_hoteis_reais(
    cidade: str = Query(..., min_length=2),
    limit: int = Query(20, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    try:
        client = GeoapifyClient()

        hoteis = client.buscar_hoteis_reais(
            cidade=cidade,
            limit=limit,
            offset=offset,
        )

        return {
            "cidade": cidade,
            "total": len(hoteis),
            "limit": limit,
            "offset": offset,
            "hoteis": hoteis,
        }

    except GeoapifyError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc),
        ) from exc