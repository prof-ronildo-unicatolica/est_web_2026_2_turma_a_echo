import { useSyncExternalStore } from "react"
import { Navigate } from "react-router-dom"
import { getToken, subscribe } from "../services/auth"

export default function ProtectedRoute({ children }) {
  const token = useSyncExternalStore(subscribe, getToken, getToken)

  if (!token) {
    return <Navigate to="/login" replace />
  }

  return children
}