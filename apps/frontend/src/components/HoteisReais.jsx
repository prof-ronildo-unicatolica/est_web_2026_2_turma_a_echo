import { useState } from "react"
import { apiGet } from "../services/api"

export default function HoteisReais() {
  const [cidade, setCidade] = useState("")
  const [hoteis, setHoteis] = useState([])
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState("")
  const [cidadeBuscada, setCidadeBuscada] = useState("")

  async function buscarHoteis(event) {
    event.preventDefault()

    if (!cidade.trim()) {
      setErro("Informe uma cidade para realizar a busca.")
      return
    }

    setCarregando(true)
    setErro("")
    setHoteis([])

    try {
      const resultado = await apiGet(
        `/hoteis/reais?cidade=${encodeURIComponent(cidade.trim())}`
      )

      setHoteis(resultado.hoteis || [])
      setCidadeBuscada(resultado.cidade || cidade.trim())
    } catch (error) {
      setErro(error.message)
      setCidadeBuscada("")
    } finally {
      setCarregando(false)
    }
  }

  return (
    <section className="hotels-page">
      <div className="hotels-header">
        <span className="home-section-label">HOSPEDAGEM</span>

        <h2>Encontre seu hotel</h2>

        <p>
          Pesquise hotéis reais por cidade e encontre opções para sua viagem.
        </p>
      </div>

      <form onSubmit={buscarHoteis} className="hotel-search">
        <div className="hotel-search-input">
          <span>📍</span>

          <input
            type="text"
            placeholder="Digite uma cidade, como Palmas"
            value={cidade}
            onChange={(event) => setCidade(event.target.value)}
            aria-label="Cidade"
          />
        </div>

        <button
          type="submit"
          className="btn btn-primary hotel-search-button"
          disabled={carregando}
        >
          {carregando ? "Buscando..." : "Buscar hotéis"}
        </button>
      </form>

      {erro && (
        <div className="alert alert-danger mt-4" role="alert">
          {erro}
        </div>
      )}

      {carregando && (
        <div className="hotel-loading">
          <div className="spinner-border text-primary" role="status">
            <span className="visually-hidden">Carregando...</span>
          </div>

          <span>Buscando hotéis...</span>
        </div>
      )}

      {!carregando && cidadeBuscada && !erro && (
        <div className="hotel-results-header">
          <div>
            <span className="home-section-label">RESULTADOS</span>

            <h3>Hotéis em {cidadeBuscada}</h3>
          </div>

          <span className="hotel-count">
            {hoteis.length} encontrados
          </span>
        </div>
      )}

      <div className="row g-4">
        {hoteis.map((hotel) => (
          <div className="col-md-6 col-xl-4" key={hotel.external_id}>
            <article className="card hotel-card">
              {hotel.imagem_url ? (
                <div className="hotel-image-wrapper">
                  <img
                    src={hotel.imagem_url}
                    className="hotel-image"
                    alt={hotel.nome || "Hotel"}
                  />
                </div>
              ) : (
                <div className="hotel-image-placeholder">
                  🏨
                </div>
              )}

              <div className="card-body hotel-card-body">
                <span className="hotel-source">
                  HOTEL REAL
                </span>

                <h3 className="hotel-name">
                  {hotel.nome || "Hotel sem nome"}
                </h3>

                {hotel.endereco && (
                  <p className="hotel-info">
                    <span>📍</span>
                    {hotel.endereco}
                  </p>
                )}

                {hotel.telefone && (
                  <p className="hotel-info">
                    <span>📞</span>
                    {hotel.telefone}
                  </p>
                )}

                {hotel.website && (
                  <a
                    href={hotel.website}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-outline-primary hotel-button"
                  >
                    Ver site
                  </a>
                )}
              </div>
            </article>
          </div>
        ))}
      </div>

      {!carregando && cidadeBuscada && hoteis.length === 0 && !erro && (
        <div className="hotel-empty">
          <div className="hotel-empty-icon">🏨</div>

          <h3>Nenhum hotel encontrado</h3>

          <p>
            Não encontramos hotéis para{" "}
            <strong>{cidadeBuscada}</strong>.
            Tente pesquisar outra cidade.
          </p>
        </div>
      )}
    </section>
  )
}