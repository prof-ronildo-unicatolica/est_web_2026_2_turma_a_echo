import pytest
from fastapi import HTTPException

from app.api.v1.hoteis_reais import listar_hoteis_reais
from app.integrations.geoapify import GeoapifyClient, GeoapifyError


def test_listar_hoteis_reais_retorna_hoteis(monkeypatch):
    def fake_buscar_hoteis_reais(self, cidade, limit, offset):
        assert cidade == "Fortaleza"
        assert limit == 3
        assert offset == 0

        return [
            {
                "external_id": "hotel-1",
                "fonte": "geoapify",
                "nome": "Hotel Teste",
                "endereco": "Av. Beira-Mar, Fortaleza",
                "cidade": "Fortaleza",
                "latitude": -3.72,
                "longitude": -38.52,
            }
        ]

    monkeypatch.setattr(
        GeoapifyClient,
        "buscar_hoteis_reais",
        fake_buscar_hoteis_reais,
    )

    response = listar_hoteis_reais(
        cidade="Fortaleza",
        limit=3,
        offset=0,
    )

    assert response["cidade"] == "Fortaleza"
    assert response["total"] == 1
    assert response["hoteis"][0]["nome"] == "Hotel Teste"


def test_listar_hoteis_reais_trata_erro_geoapify(monkeypatch):
    def fake_buscar_hoteis_reais(self, cidade, limit, offset):
        raise GeoapifyError("Cidade não encontrada.")

    monkeypatch.setattr(
        GeoapifyClient,
        "buscar_hoteis_reais",
        fake_buscar_hoteis_reais,
    )

    with pytest.raises(HTTPException) as exc_info:
        listar_hoteis_reais(
            cidade="CidadeInexistente",
            limit=20,
            offset=0,
        )

    assert exc_info.value.status_code == 502
    assert exc_info.value.detail == "Cidade não encontrada."