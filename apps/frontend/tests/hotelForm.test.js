import { afterEach, describe, it } from "node:test"
import assert from "node:assert/strict"

import {
  carregarDadosHotel,
  montarPayloadHotel,
  salvarHotel,
} from "../src/services/hotelForm.js"

const API_URL = "http://localhost:8000/api/v1"
const originalFetch = globalThis.fetch
const originalLocalStorage = globalThis.localStorage

const cidades = [
  { id: "cidade-1", nome: "Quixadá" },
  { id: "cidade-2", nome: "Banabuiú" },
]

function resposta(status, body) {
  return {
    status,
    ok: status >= 200 && status < 300,
    text: async () => body === null ? "" : JSON.stringify(body),
  }
}

function configurarFetch(callback) {
  globalThis.localStorage = {
    getItem: () => "token-teste",
    removeItem: () => {},
  }
  globalThis.fetch = callback
}

afterEach(() => {
  globalThis.fetch = originalFetch
  globalThis.localStorage = originalLocalStorage
})

describe("serviço do formulário de hotéis", () => {
  it("carrega as cidades disponíveis para o formulário", async () => {
    configurarFetch(async (url) => {
      assert.equal(url, `${API_URL}/cidades`)
      return resposta(200, cidades)
    })

    const resultado = await carregarDadosHotel()

    assert.deepEqual(resultado.cidades, cidades)
    assert.equal(resultado.hotel, null)
  })

  it("carrega cidades e dados do hotel ao editar", async () => {
    const hotel = {
      id: "hotel-1",
      nome: "Hotel Central",
      cidade_id: "cidade-1",
      estrelas: 4,
    }

    configurarFetch(async (url) => {
      if (url === `${API_URL}/cidades`) {
        return resposta(200, cidades)
      }

      if (url === `${API_URL}/hoteis/hotel-1`) {
        return resposta(200, hotel)
      }

      throw new Error(`Endpoint inesperado: ${url}`)
    })

    const resultado = await carregarDadosHotel("hotel-1")

    assert.deepEqual(resultado.cidades, cidades)
    assert.deepEqual(resultado.hotel, hotel)
  })

  it("monta o payload normalizando o nome e as estrelas", () => {
    const payload = montarPayloadHotel({
      nome: "  Hotel Central  ",
      cidadeId: "cidade-1",
      estrelas: "4",
      cidades,
    })

    assert.deepEqual(payload, {
      nome: "Hotel Central",
      cidade_id: "cidade-1",
      estrelas: 4,
    })
  })

  it("rejeita nome vazio", () => {
    assert.throws(
      () => montarPayloadHotel({
        nome: "   ",
        cidadeId: "cidade-1",
        estrelas: "3",
        cidades,
      }),
      { message: "Informe o nome do hotel." }
    )
  })

  it("rejeita cidade que não está na lista carregada", () => {
    assert.throws(
      () => montarPayloadHotel({
        nome: "Hotel Central",
        cidadeId: "cidade-invalida",
        estrelas: "3",
        cidades,
      }),
      { message: "Selecione uma cidade válida." }
    )
  })

  it("rejeita quantidade de estrelas fora do intervalo permitido", () => {
    assert.throws(
      () => montarPayloadHotel({
        nome: "Hotel Central",
        cidadeId: "cidade-1",
        estrelas: "6",
        cidades,
      }),
      { message: "Selecione uma quantidade válida de estrelas." }
    )
  })

  it("cria um hotel usando POST", async () => {
    const payload = {
      nome: "Hotel Central",
      cidade_id: "cidade-1",
      estrelas: 3,
    }

    configurarFetch(async (url, options) => {
      assert.equal(url, `${API_URL}/hoteis`)
      assert.equal(options.method, "POST")
      assert.deepEqual(JSON.parse(options.body), payload)
      return resposta(201, { id: "hotel-novo", ...payload })
    })

    const resultado = await salvarHotel(null, payload)

    assert.equal(resultado.id, "hotel-novo")
  })

  it("atualiza um hotel existente usando PUT", async () => {
    const payload = {
      nome: "Hotel Atualizado",
      cidade_id: "cidade-2",
      estrelas: 5,
    }

    configurarFetch(async (url, options) => {
      assert.equal(url, `${API_URL}/hoteis/hotel-1`)
      assert.equal(options.method, "PUT")
      assert.deepEqual(JSON.parse(options.body), payload)
      return resposta(200, { id: "hotel-1", ...payload })
    })

    const resultado = await salvarHotel("hotel-1", payload)

    assert.equal(resultado.nome, "Hotel Atualizado")
  })

  it("propaga erros ao carregar cidades", async () => {
    configurarFetch(async () =>
      resposta(500, { detail: "Falha ao carregar cidades." })
    )

    await assert.rejects(carregarDadosHotel(), {
      message: "Falha ao carregar cidades.",
    })
  })
})
