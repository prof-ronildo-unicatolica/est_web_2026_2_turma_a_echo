import { clearToken, getToken } from "./auth"

// Em desenvolvimento o Vite repassa /api para o backend (vite.config.js) e, no
// Docker, o nginx faz o mesmo. VITE_API_URL permite configurar outro host.
const API_URL = import.meta.env?.VITE_API_URL ?? "/api/v1"

const ERRO_PADRAO = "Erro ao acessar a API"

function getHeaders() {
  const token = getToken()

  return {
    "Content-Type": "application/json",
    ...(token && {
      Authorization: `Bearer ${token}`,
    }),
  }
}

async function lerCorpo(response) {
  if (response.status === 204) {
    return null
  }

  const texto = await response.text()

  if (!texto) {
    return null
  }

  try {
    return JSON.parse(texto)
  } catch {
    return { detail: texto }
  }
}

function mensagemDeErro(data) {
  const detail = data?.detail

  if (typeof detail === "string") {
    return detail
  }

  if (Array.isArray(detail)) {
    return detail.map((erro) => erro.msg).join("; ")
  }

  return ERRO_PADRAO
}

async function handleResponse(response, endpoint) {
  const data = await lerCorpo(response)

  if (response.status === 401 && endpoint !== "/auth/login") {
    clearToken()
    window.location.href = "/login"
    throw new Error("Sessão expirada")
  }

  if (!response.ok) {
    throw new Error(mensagemDeErro(data))
  }

  return data
}

async function request(method, endpoint, data) {
  const response = await fetch(`${API_URL}${endpoint}`, {
    method,
    headers: getHeaders(),
    ...(data !== undefined && { body: JSON.stringify(data) }),
  })

  return handleResponse(response, endpoint)
}

export function apiGet(endpoint) {
  return request("GET", endpoint)
}

export function apiPost(endpoint, data) {
  return request("POST", endpoint, data)
}

export function apiPut(endpoint, data) {
  return request("PUT", endpoint, data)
}

export function apiDelete(endpoint) {
  return request("DELETE", endpoint)
}

export default API_URL
