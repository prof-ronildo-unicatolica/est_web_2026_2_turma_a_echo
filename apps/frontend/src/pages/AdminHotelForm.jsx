import { useEffect, useState } from "react"
import { apiGet } from "../services/api"

export default function AdminHotelForm() {
  const [nome, setNome] = useState("")
  const [cidadeId, setCidadeId] = useState("")
  const [cidades, setCidades] = useState([])

  useEffect(() => {
    async function carregarCidades() {
      try {
        const dados = await apiGet("/cidades")
        setCidades(dados)
      } catch (error) {
        console.error("Erro ao carregar cidades:", error)
      }
    }

    carregarCidades()
  }, [])

  function handleSubmit(event) {
    event.preventDefault()

    console.log({
      nome,
      cidade_id: cidadeId,
    })
  }

  return (
    <section className="admin-form-page">
      <div className="admin-form-header">
        <span className="home-section-label">ADMINISTRAÇÃO</span>

        <h1>Novo Hotel</h1>

        <p>
          Cadastre um novo hotel no sistema.
        </p>
      </div>

      <div className="card admin-form-card">
        <div className="card-body">
          <div className="admin-form-title">
            <div className="admin-form-icon">🏨</div>

            <div>
              <h2>Informações do hotel</h2>
              <p>Preencha os dados abaixo para cadastrar o hotel.</p>
            </div>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="mb-4">
              <label htmlFor="nome-hotel" className="form-label">
                Nome do hotel
              </label>

              <input
                id="nome-hotel"
                type="text"
                className="form-control"
                placeholder="Digite o nome do hotel"
                value={nome}
                onChange={(e) => setNome(e.target.value)}
                required
              />
            </div>

            <div className="mb-4">
              <label htmlFor="cidade-hotel" className="form-label">
                Cidade
              </label>

              <select
                id="cidade-hotel"
                className="form-select"
                value={cidadeId}
                onChange={(e) => setCidadeId(e.target.value)}
                required
              >
                <option value="">
                  Selecione uma cidade
                </option>

                {cidades.map((cidade) => (
                  <option
                    key={cidade.id}
                    value={cidade.id}
                  >
                    {cidade.nome}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="submit"
              className="btn btn-primary admin-form-button"
            >
              Salvar hotel
            </button>
          </form>
        </div>
      </div>
    </section>
  )
}