import { useEffect, useState } from "react"
import { apiGet } from "../services/api"

export default function Home() {
  const [dados, setDados] = useState(null)

  useEffect(() => {
    apiGet("/sobre")
      .then(setDados)
      .catch(() => setDados(null))
  }, [])

  return (
    <section className="home-page">
      <div className="home-hero">
        <div className="home-overlay" />

        <div className="home-hero-content">
          <span className="home-badge">HOTELARIA • ESTÁGIO II</span>

          <h1>
            Encontre o hotel ideal
            <br />
            para sua viagem
          </h1>

          <p>
            Pesquise hotéis por cidade, compare opções e
            faça sua reserva de forma simples e segura.
          </p>

          <form
            className="home-search"
            onSubmit={(event) => {
              event.preventDefault()
              window.location.href = "/hoteis"
            }}
          >
            <div className="home-search-input">
              <span>📍</span>
              <input
                type="text"
                placeholder="Digite uma cidade, como Palmas"
              />
            </div>

            <button type="submit" className="home-search-button">
              🔍 Buscar hotéis
            </button>
          </form>
        </div>
      </div>

      <div className="home-benefits">
        <div className="home-benefit">
          <div className="home-benefit-icon">🏨</div>
          <div>
            <h3>Diversas opções</h3>
            <p>Hotéis para diferentes perfis e destinos.</p>
          </div>
        </div>

        <div className="home-benefit">
          <div className="home-benefit-icon">📅</div>
          <div>
            <h3>Reservas seguras</h3>
            <p>Gerencie sua hospedagem com praticidade.</p>
          </div>
        </div>

        <div className="home-benefit">
          <div className="home-benefit-icon">🛡️</div>
          <div>
            <h3>Plataforma confiável</h3>
            <p>Uma experiência simples e organizada.</p>
          </div>
        </div>
      </div>

      {dados && (
        <div className="home-project">
          <span className="home-section-label">SOBRE O PROJETO</span>
          <h2>{dados.equipe}</h2>

          <div className="home-project-details">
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
        </div>
      )}
    </section>
  )
}