import { apiGet, apiPost, apiPut } from "./api.js"

export const OPCOES_ESTRELAS = [1, 2, 3, 4, 5]

export async function carregarDadosHotel(id = null) {
  const requisicoes = [apiGet("/cidades")]

  if (id) {
    requisicoes.push(apiGet(`/hoteis/${id}`))
  }

  const [cidades, hotel] = await Promise.all(requisicoes)

  return { cidades, hotel: hotel || null }
}

export function montarPayloadHotel({ nome, cidadeId, estrelas, cidades }) {
  const nomeNormalizado = nome.trim()

  if (!nomeNormalizado) {
    throw new Error("Informe o nome do hotel.")
  }

  if (!cidadeId || !cidades.some((cidade) => cidade.id === cidadeId)) {
    throw new Error("Selecione uma cidade válida.")
  }

  const quantidadeEstrelas = Number(estrelas)

  if (!OPCOES_ESTRELAS.includes(quantidadeEstrelas)) {
    throw new Error("Selecione uma quantidade válida de estrelas.")
  }

  return {
    nome: nomeNormalizado,
    cidade_id: cidadeId,
    estrelas: quantidadeEstrelas,
  }
}

export async function salvarHotel(id, payload) {
  if (id) {
    return apiPut(`/hoteis/${id}`, payload)
  }

  return apiPost("/hoteis", payload)
}
