import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from app.core.config import settings


class GeoapifyError(Exception):
    """Erro nas operações realizadas contra a Geoapify."""


class GeoapifyClient:
    BASE_URL = "https://api.geoapify.com"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or settings.GEOAPIFY_API_KEY

    def _get(
        self,
        path: str,
        params: dict[str, Any],
    ) -> dict[str, Any]:
        if not self.api_key:
            raise GeoapifyError(
                "GEOAPIFY_API_KEY não configurada."
            )

        query = {
            **params,
            "apiKey": self.api_key,
        }

        url = f"{self.BASE_URL}{path}?{urlencode(query)}"

        request = Request(
            url,
            headers={
                "Accept": "application/json",
                "User-Agent": "Hotelaria-Core-Service/1.0",
            },
            method="GET",
        )

        try:
            with urlopen(request, timeout=20) as response:
                body = response.read().decode("utf-8")
                return json.loads(body)

        except HTTPError as exc:
            try:
                error_body = exc.read().decode("utf-8")
            except Exception:
                error_body = ""

            raise GeoapifyError(
                f"Geoapify HTTP {exc.code}: "
                f"{error_body or exc.reason}"
            ) from exc

        except URLError as exc:
            raise GeoapifyError(
                f"Não foi possível conectar à Geoapify: {exc.reason}"
            ) from exc

        except json.JSONDecodeError as exc:
            raise GeoapifyError(
                "A Geoapify retornou uma resposta inválida."
            ) from exc

    def geocode_city(self, cidade: str) -> dict[str, Any]:
        """Localiza uma cidade e retorna seus dados."""

        cidade = cidade.strip()

        if not cidade:
            raise GeoapifyError(
                "O nome da cidade não pode estar vazio."
            )

        data = self._get(
            "/v1/geocode/search",
            {
                "text": f"{cidade}, Brazil",
                "filter": "countrycode:br",
                "limit": 5,
                "format": "json",
                "lang": "pt",
            },
        )

        results = data.get("results") or []

        if not results:
            raise GeoapifyError(
                f"Cidade '{cidade}' não encontrada."
            )

        cidade_normalizada = cidade.casefold()

        for result in results:
            nome = str(
                result.get("city")
                or result.get("name")
                or ""
            ).strip()

            if nome.casefold() == cidade_normalizada:
                return result

        return results[0]

    def buscar_hoteis(
        self,
        cidade: str,
        limit: int = 20,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Busca hotéis dentro dos limites da cidade."""

        if limit < 1 or limit > 500:
            raise GeoapifyError(
                "O limite deve estar entre 1 e 500."
            )

        if offset < 0:
            raise GeoapifyError(
                "O offset não pode ser negativo."
            )

        cidade_data = self.geocode_city(cidade)

        place_id = cidade_data.get("place_id")

        if not place_id:
            raise GeoapifyError(
                f"A cidade '{cidade}' não possui place_id."
            )

        return self._get(
            "/v2/places",
            {
                "categories": "accommodation.hotel",
                "filter": f"place:{place_id}",
                "limit": limit,
                "offset": offset,
                "lang": "pt",
            },
        )

    def buscar_detalhes(
        self,
        place_id: str,
    ) -> dict[str, Any]:
        """Busca detalhes de um hotel pelo place_id."""

        if not place_id:
            raise GeoapifyError(
                "place_id é obrigatório."
            )

        return self._get(
            "/v2/place-details",
            {
                "id": place_id,
                "lang": "pt",
            },
        )

    def buscar_hoteis_reais(
        self,
        cidade: str,
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Retorna hotéis reais em formato simplificado."""

        data = self.buscar_hoteis(
            cidade=cidade,
            limit=limit,
            offset=offset,
        )

        features = data.get("features") or []

        hoteis: list[dict[str, Any]] = []

        for feature in features:
            properties = feature.get("properties") or {}

            contact = properties.get("contact")

            telefone = None

            if isinstance(contact, dict):
                telefone = contact.get("phone")

            if not telefone:
                telefone = properties.get("phone")

            hoteis.append(
                {
                    "external_id": properties.get("place_id"),
                    "fonte": "geoapify",
                    "nome": properties.get("name"),
                    "endereco": properties.get("formatted"),
                    "cidade": properties.get("city"),
                    "estado": properties.get("state"),
                    "pais": properties.get("country"),
                    "latitude": properties.get("lat"),
                    "longitude": properties.get("lon"),
                    "telefone": telefone,
                    "website": properties.get("website"),
                    "imagem_url": properties.get("image"),
                    "descricao": properties.get("description"),
                }
            )

        return hoteis