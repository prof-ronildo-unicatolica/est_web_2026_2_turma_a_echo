import { Link } from "react-router-dom"
import { useState } from "react"

export default function AdminHoteis() {
  const [hoteis, setHoteis] = useState([
    {
      id: 1,
      nome: "Hotel Central",
      cidade: "Fortaleza",
    },
    {
      id: 2,
      nome: "Hotel Juazeiro",
      cidade: "Juazeiro do Norte",
    },
    {
      id: 3,
      nome: "Hotel Quixadá",
      cidade: "Quixadá",
    },
  ])

  function excluirHotel(id) {
    const confirmar = window.confirm(
      "Deseja realmente excluir este hotel?"
    )

    if (!confirmar) {
      return
    }

    setHoteis(
      hoteis.filter((hotel) => hotel.id !== id)
    )
  }

  return (
    <section className="admin-hotels-page">
      <div className="admin-page-header">
        <div>
          <span className="home-section-label">
            ADMINISTRAÇÃO
          </span>

          <h1>Hotéis cadastrados</h1>

          <p>
            Gerencie os hotéis disponíveis no sistema.
          </p>
        </div>

        <Link
          to="/admin/hoteis/novo"
          className="btn btn-primary"
        >
          + Novo Hotel
        </Link>
      </div>

      <div className="card admin-hotels-card">
        <div className="card-body">
          <div className="admin-card-header">
            <div>
              <h2>Lista de hotéis</h2>
              <span>
                {hoteis.length}{" "}
                {hoteis.length === 1 ? "hotel cadastrado" : "hotéis cadastrados"}
              </span>
            </div>
          </div>

          {hoteis.length === 0 ? (
            <div className="admin-empty">
              <div className="admin-empty-icon">🏨</div>

              <h3>Nenhum hotel cadastrado</h3>

              <p>
                Cadastre um novo hotel para começar.
              </p>

              <Link
                to="/admin/hoteis/novo"
                className="btn btn-primary"
              >
                Cadastrar hotel
              </Link>
            </div>
          ) : (
            <div className="table-responsive">
              <table className="table admin-hotels-table align-middle">
                <thead>
                  <tr>
                    <th>Hotel</th>
                    <th>Cidade</th>
                    <th className="text-end">Ações</th>
                  </tr>
                </thead>

                <tbody>
                  {hoteis.map((hotel) => (
                    <tr key={hotel.id}>
                      <td>
                        <div className="admin-hotel-name">
                          <span className="admin-hotel-icon">
                            🏨
                          </span>

                          <strong>{hotel.nome}</strong>
                        </div>
                      </td>

                      <td>
                        <span className="admin-hotel-city">
                          📍 {hotel.cidade}
                        </span>
                      </td>

                      <td className="text-end">
                        <button
                          type="button"
                          className="btn btn-sm btn-outline-primary me-2"
                          onClick={() =>
                            alert(
                              "A edição será integrada à API de Hotéis."
                            )
                          }
                        >
                          Editar
                        </button>

                        <button
                          type="button"
                          className="btn btn-sm btn-outline-danger"
                          onClick={() =>
                            excluirHotel(hotel.id)
                          }
                        >
                          Excluir
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </section>
  )
}