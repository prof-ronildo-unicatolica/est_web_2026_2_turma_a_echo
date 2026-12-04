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
      setErro("Informe uma cidade.")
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
    } finally {
      setCarregando(false)
    }
  }

  return (
    <div>
      <form onSubmit={buscarHoteis} className="mb-4">
        <div className="input-group">
          <input
            type="text"
            className="form-control"
            placeholder="Digite a cidade"
            value={cidade}
            onChange={(event) => setCidade(event.target.value)}
          />

          <button
            type="submit"
            className="btn btn-primary"
            disabled={carregando}
          >
            {carregando ? "Buscando..." : "Buscar"}
          </button>
        </div>
      </form>

      {erro && (
        <div className="alert alert-danger" role="alert">
          {erro}
        </div>
      )}

      {cidadeBuscada && !erro && (
        <h2 className="h5 mb-3">
          Hotéis encontrados em {cidadeBuscada}
        </h2>
      )}

      <div className="row g-4">
        {hoteis.map((hotel) => (
          <div className="col-md-6 col-lg-4" key={hotel.external_id}>
            <div className="card hotel-card">
              {hotel.imagem_url && (
                <img
                  src={hotel.imagem_url}
                  className="card-img-top"
                  alt={hotel.nome || "Hotel"}
                  style={{ height: "200px", objectFit: "cover" }}
                />
              )}

              <div className="card-body">
                <h3 className="h5 card-title">
                  {hotel.nome || "Hotel sem nome"}
                </h3>

                {hotel.endereco && (
                  <p className="card-text">
                    📍 {hotel.endereco}
                  </p>
                )}

                {hotel.telefone && (
                  <p className="card-text">
                    📞 {hotel.telefone}
                  </p>
                )}

                {hotel.website && (
                  <a
                    href={hotel.website}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-outline-primary"
                  >
                    Visitar site
                  </a>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {!carregando && cidadeBuscada && hoteis.length === 0 && !erro && (
        <div className="alert alert-warning">
          Nenhum hotel encontrado para esta cidade.
        </div>
      )}
    </div>
  )
}