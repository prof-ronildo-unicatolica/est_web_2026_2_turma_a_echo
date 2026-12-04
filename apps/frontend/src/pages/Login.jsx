import { useState } from "react"
import { apiGet, apiPost } from "../services/api"

export default function Login() {
  const [email, setEmail] = useState("")
  const [senha, setSenha] = useState("")

  async function handleSubmit(event) {
    event.preventDefault()

    try {
      const data = await apiPost("/auth/login", {
        email,
        senha,
      })

      const token = data.access_token || data.token

      localStorage.setItem("token", token)
      const usuario = await apiGet("/auth/me")
      console.log(usuario)

      alert("Login realizado com sucesso!")
    } catch (error) {
      alert(error.message)
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-header">
          <span className="home-section-label">HOTELARIA</span>

          <h1>Bem-vindo de volta</h1>

          <p>
            Entre na sua conta para acessar suas reservas.
          </p>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label htmlFor="email" className="form-label">
              E-mail
            </label>

            <input
              id="email"
              type="email"
              className="form-control"
              placeholder="seu@email.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div className="mb-4">
            <label htmlFor="senha" className="form-label">
              Senha
            </label>

            <input
              id="senha"
              type="password"
              className="form-control"
              placeholder="Digite sua senha"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              required
            />
          </div>

          <button type="submit" className="btn btn-primary login-button">
            Entrar
          </button>
        </form>
      </div>
    </div>
  )
}