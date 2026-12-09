import { useEffect, useState } from "react"
import { Link, useNavigate } from "react-router-dom"
import { apiDelete, apiGet } from "../services/api"

export default function AdminHoteis() {
  const navigate = useNavigate()
  const [hoteis, setHoteis] = useState([])
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState("")
  const [excluindoId, setExcluindoId] = useState(null)

  useEffect(() => {
    let ativo = true

    async function carregarHoteis() {
      setErro("")
      setCarregando(true)

      try {
        const dados = await apiGet("/hoteis")

        if (ativo) {
          setHoteis(dados)
        }
      } catch (error) {
        if (ativo) {
          setErro(error.message || "Não foi possível carregar os hotéis.")
        }
      } finally {
        if (ativo) {
          setCarregando(false)
        }
      }
    }

    carregarHoteis()

    return () => {
      ativo = false
    }
  }, [])

  async function excluirHotel(hotel) {
    const confirmar = window.confirm(
      `Deseja realmente excluir o hotel "${hotel.nome}"?`
    )

    if (!confirmar) {
      return
    }

    setErro("")
    setExcluindoId(hotel.id)

    try {
      await apiDelete(`/hoteis/${hotel.id}`)
      setHoteis((atuais) =>
        atuais.filter((item) => item.id !== hotel.id)
      )
    } catch (error) {
      setErro(error.message || "Não foi possível excluir o hotel.")
    } finally {
      setExcluindoId(null)
    }
  }

  return (
    <div>
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h1>Administração de Hotéis</h1>
          <p>Gerencie os hotéis cadastrados no sistema.</p>
        </div>

        <Link to="/admin/hoteis/novo" className="btn btn-primary">
          Novo Hotel
        </Link>
      </div>

      {erro && (
        <div className="alert alert-danger" role="alert">
          {erro}
        </div>
      )}

      <div className="card">
        <div className="card-body">
          <h5 className="card-title mb-3">Hotéis cadastrados</h5>

          {carregando ? (
            <p role="status">Carregando hotéis...</p>
          ) : hoteis.length === 0 ? (
            <p className="text-muted">Nenhum hotel cadastrado.</p>
          ) : (
            <div className="table-responsive">
              <table className="table table-striped table-hover">
                <thead>
                  <tr>
                    <th>Nome</th>
                    <th>Cidade</th>
                    <th>Estrelas</th>
                    <th>Ações</th>
                  </tr>
                </thead>

                <tbody>
                  {hoteis.map((hotel) => (
                    <tr key={hotel.id}>
                      <td>{hotel.nome}</td>
                      <td>{hotel.cidade?.nome || "—"}</td>
                      <td>
                        {"★".repeat(hotel.estrelas)}
                        {"☆".repeat(5 - hotel.estrelas)}
                        {" "}
                        ({hotel.estrelas})
                      </td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-sm btn-warning me-2"
                          onClick={() =>
                            navigate(`/admin/hoteis/${hotel.id}/editar`)
                          }
                        >
                          Editar
                        </button>

                        <button
                          type="button"
                          className="btn btn-sm btn-danger"
                          disabled={excluindoId === hotel.id}
                          onClick={() => excluirHotel(hotel)}
                        >
                          {excluindoId === hotel.id
                            ? "Excluindo..."
                            : "Excluir"}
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
    </div>
  )
}
