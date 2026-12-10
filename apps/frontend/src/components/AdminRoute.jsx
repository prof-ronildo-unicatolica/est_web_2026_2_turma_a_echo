import { useEffect, useState, useSyncExternalStore } from "react"
import { Navigate } from "react-router-dom"
import { apiGet } from "../services/api"
import { getToken, subscribe } from "../services/auth"

export default function AdminRoute({ children }) {
  const token = useSyncExternalStore(subscribe, getToken, getToken)

  const [resultado, setResultado] = useState({
    token: null,
    usuario: null,
  })

  useEffect(() => {
    if (!token) return

    let ativo = true

    apiGet("/auth/me")
      .then((dados) => {
        if (ativo) {
          setResultado({
            token,
            usuario: dados,
          })
        }
      })
      .catch(() => {
        if (ativo) {
          setResultado({
            token,
            usuario: null,
          })
        }
      })

    return () => {
      ativo = false
    }
  }, [token])

  if (!token) {
    return <Navigate to="/login" replace />
  }

  const resultadoAtual =
    resultado.token === token ? resultado : null

  if (!resultadoAtual) {
    return <p>Carregando...</p>
  }

  if (!resultadoAtual.usuario?.is_admin) {
    return <Navigate to="/" replace />
  }

  return children
}
