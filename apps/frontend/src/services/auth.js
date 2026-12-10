let tokenAtual =
  typeof localStorage !== "undefined"
    ? localStorage.getItem("token")
    : null

const listeners = new Set()

function notificar() {
  listeners.forEach((listener) => listener())
}

function atualizarToken(token) {
  tokenAtual = token
  notificar()
}

export function getToken() {
  return tokenAtual
}

export function subscribe(listener) {
  listeners.add(listener)

  function sincronizarEntreAbas(event) {
    if (event.key === "token") {
      atualizarToken(event.newValue)
    }
  }

  window.addEventListener("storage", sincronizarEntreAbas)

  return () => {
    listeners.delete(listener)
    window.removeEventListener("storage", sincronizarEntreAbas)
  }
}

export function setToken(token) {
  localStorage.setItem("token", token)
  atualizarToken(token)
}

export function clearToken() {
  localStorage.removeItem("token")
  atualizarToken(null)
}
