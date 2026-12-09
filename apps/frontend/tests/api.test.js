import { afterEach, describe, it } from "node:test"
import assert from "node:assert/strict"

import {
  apiDelete,
  apiGet,
  apiPost,
  apiPut,
} from "../src/services/api.js"

const API_URL = "http://localhost:8000/api/v1"

const originalFetch = globalThis.fetch
const originalLocalStorage = globalThis.localStorage
const originalWindow = globalThis.window

function configurarAmbiente({ token = "token-teste", fetchMock } = {}) {
  const removidos = []

  globalThis.localStorage = {
    getItem: () => token,
    removeItem: (key) => removidos.push(key),
  }

  globalThis.window = {
    location: { href: "" },
  }

  globalThis.fetch = fetchMock

  return { removidos }
}

function resposta({ status = 200, body = {} } = {}) {
  return {
    status,
    ok: status >= 200 && status < 300,
    text: async () => body === null ? "" : JSON.stringify(body),
  }
}

afterEach(() => {
  globalThis.fetch = originalFetch
  globalThis.localStorage = originalLocalStorage
  globalThis.window = originalWindow
})

describe("serviço de API", () => {
  it("faz GET enviando o token de autenticação", async () => {
    configurarAmbiente({
      fetchMock: async (url, options) => {
        assert.equal(url, `${API_URL}/hoteis`)
        assert.equal(options.headers.Authorization, "Bearer token-teste")
        return resposta({ body: [{ id: "hotel-1", nome: "Hotel Central" }] })
      },
    })

    const dados = await apiGet("/hoteis")

    assert.equal(dados[0].nome, "Hotel Central")
  })

  it("faz POST com o payload de criação do hotel", async () => {
    const payload = {
      nome: "Hotel Central",
      cidade_id: "cidade-1",
      estrelas: 4,
    }

    configurarAmbiente({
      fetchMock: async (url, options) => {
        assert.equal(url, `${API_URL}/hoteis`)
        assert.equal(options.method, "POST")
        assert.deepEqual(JSON.parse(options.body), payload)
        return resposta({ status: 201, body: { id: "hotel-1", ...payload } })
      },
    })

    const dados = await apiPost("/hoteis", payload)

    assert.equal(dados.id, "hotel-1")
  })

  it("faz PUT com os dados atualizados do hotel", async () => {
    const payload = {
      nome: "Hotel Atualizado",
      cidade_id: "cidade-2",
      estrelas: 5,
    }

    configurarAmbiente({
      fetchMock: async (url, options) => {
        assert.equal(url, `${API_URL}/hoteis/hotel-1`)
        assert.equal(options.method, "PUT")
        assert.deepEqual(JSON.parse(options.body), payload)
        return resposta({ body: { id: "hotel-1", ...payload } })
      },
    })

    const dados = await apiPut("/hoteis/hotel-1", payload)

    assert.equal(dados.nome, "Hotel Atualizado")
  })

  it("faz DELETE e aceita resposta 204 sem corpo", async () => {
    configurarAmbiente({
      fetchMock: async (url, options) => {
        assert.equal(url, `${API_URL}/hoteis/hotel-1`)
        assert.equal(options.method, "DELETE")
        return resposta({ status: 204, body: null })
      },
    })

    const resultado = await apiDelete("/hoteis/hotel-1")

    assert.equal(resultado, null)
  })

  it("propaga a mensagem de erro retornada pela API", async () => {
    configurarAmbiente({
      fetchMock: async () =>
        resposta({
          status: 404,
          body: { detail: "Hotel não encontrado." },
        }),
    })

    await assert.rejects(
      apiGet("/hoteis/hotel-inexistente"),
      { message: "Hotel não encontrado." }
    )
  })

  it("remove o token e redireciona quando a sessão expira", async () => {
    const ambiente = configurarAmbiente({
      fetchMock: async () => resposta({ status: 401, body: {} }),
    })

    await assert.rejects(apiGet("/hoteis"), {
      message: "Sessão expirada",
    })

    assert.deepEqual(ambiente.removidos, ["token"])
    assert.equal(globalThis.window.location.href, "/login")
  })
})
