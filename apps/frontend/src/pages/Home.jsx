import { useEffect, useState } from "react"
import { apiGet } from "../services/api"

export default function Home() {
  const [dados, setDados] = useState(null)
  const [erro, setErro] = useState("")

  useEffect(() => {
    apiGet("/sobre")
      .then(setDados)
      .catch(() => setErro("Não foi possível conectar com o backend."))
  }, [])

  return (
    <div className="home-page">
      <section className="home-hero">
        <div>
          <span className="home-badge">HOTELARIA</span>

          <h1>Sistema de Reservas</h1>

          <p>
            Encontre hotéis, consulte informações e gerencie suas reservas
            de forma simples e organizada.
          </p>

          <a href="/hoteis" className="btn btn-primary btn-lg">
            Explorar hotéis
          </a>
        </div>
      </section>

      {erro && (
        <div className="alert alert-danger mt-4">
          {erro}
        </div>
      )}

      {dados && (
        <section className="home-info mt-4">
          <div className="card">
            <div className="card-body">
              <span className="home-section-label">
                SOBRE O PROJETO
              </span>

              <h2 className="h4 mt-2 mb-4">
                {dados.equipe}
              </h2>

              <div className="home-details">
                <div>
                  <span>Professor</span>
                  <strong>{dados.professor.nome}</strong>
                </div>

                <div>
                  <span>Ano</span>
                  <strong>{dados.ano}</strong>
                </div>

                <div>
                  <span>Semestre</span>
                  <strong>{dados.semestre}</strong>
                </div>
              </div>

              <div className="alert alert-success mt-4 mb-0">
                Backend conectado com sucesso!
              </div>
            </div>
          </div>
        </section>
      )}
    </div>
  )
}