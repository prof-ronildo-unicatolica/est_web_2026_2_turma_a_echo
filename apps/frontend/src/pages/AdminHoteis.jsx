import { useEffect, useState } from "react"
import { Link, useNavigate } from "react-router-dom"
import { apiDelete, apiGet } from "../services/api"

export default function AdminHoteis() {
  const navigate = useNavigate()
  const [hoteis, setHoteis] = useState([])
  const [carregando, setCarregando] = useState(true)
  const [erroListagem, setErroListagem] = useState("")
  const [erroExclusao, setErroExclusao] = useState("")
  const [excluindoId, setExcluindoId] = useState(null)

  useEffect(() => {
    let ativo = true

    async function carregarHoteis() {
      setErroListagem("")
      setCarregando(true)

      try {
        const dados = await apiGet("/hoteis")

        if (ativo) {
          setHoteis(dados)
        }
      } catch (error) {
        if (ativo) {
          setErroListagem(
            error.message || "Não foi possível carregar os hotéis."
          )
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

    setErroExclusao("")
    setExcluindoId(hotel.id)

    try {
      await apiDelete(`/hoteis/${hotel.id}`)
      setHoteis((atuais) => atuais.filter((item) => item.id !== hotel.id))
    } catch (error) {
      setErroExclusao(
        error.message || "Não foi possível excluir o hotel."
      )
    } finally {
      setExcluindoId(null)
    }
  }

  function conteudo() {
    if (carregando) {
      return <p className="text-muted mb-0" role="status">Carregando hotéis...</p>
    }

    if (erroListagem) {
      return (
        <p className="text-danger mb-0" role="alert">
          Não foi possível carregar os hotéis. {erroListagem}
        </p>
      )
    }

    if (hoteis.length === 0) {
      return <p className="text-muted mb-0">Nenhum hotel cadastrado.</p>
    }

    return (
      <div className="table-responsive">
        <table className="table table-striped table-hover align-middle mb-0">
          <thead>
            <tr>
              <th scope="col">Nome</th>
              <th scope="col">Cidade</th>
              <th scope="col">Estrelas</th>
              <th scope="col" className="text-end">Ações</th>
            </tr>
          </thead>

          <tbody>
            {hoteis.map((hotel) => (
              <tr key={hotel.id}>
                <td>{hotel.nome}</td>
                <td>{hotel.cidade?.nome || "—"}</td>
                <td aria-label={`${hotel.estrelas} estrelas`}>
                  {"★".repeat(hotel.estrelas)}
                  {"☆".repeat(5 - hotel.estrelas)}
                  {" "}({hotel.estrelas})
                </td>
                <td className="text-end">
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
                    onClick={() => excluirHotel(hotel)}
                    disabled={excluindoId !== null}
                  >
                    {excluindoId === hotel.id ? "Excluindo..." : "Excluir"}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    )
  }

  return (
    <div>
      <div className="d-flex flex-wrap gap-2 justify-content-between align-items-center mb-4">
        <div>
          <h1>Administração de Hotéis</h1>
          <p className="mb-0">Gerencie os hotéis cadastrados no sistema.</p>
        </div>

        <Link to="/admin/hoteis/novo" className="btn btn-primary">
          Novo Hotel
        </Link>
      </div>

      {erroExclusao && (
        <div className="alert alert-danger" role="alert">
          Não foi possível excluir o hotel. {erroExclusao}
        </div>
      )}

      <div className="card">
        <div className="card-body">
          <h2 className="card-title h5 mb-3">Hotéis cadastrados</h2>
          {conteudo()}
        </div>
      </div>
    </div>
  )
}
