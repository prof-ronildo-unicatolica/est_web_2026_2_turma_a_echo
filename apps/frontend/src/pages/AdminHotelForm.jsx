import { useEffect, useState } from "react"
import { Link, useNavigate, useParams } from "react-router-dom"
import {
  OPCOES_ESTRELAS,
  carregarDadosHotel,
  montarPayloadHotel,
  salvarHotel,
} from "../services/hotelForm"

export default function AdminHotelForm() {
  const navigate = useNavigate()
  const { id } = useParams()
  const editando = Boolean(id)

  const [nome, setNome] = useState("")
  const [cidadeId, setCidadeId] = useState("")
  const [estrelas, setEstrelas] = useState("3")
  const [cidades, setCidades] = useState([])
  const [erro, setErro] = useState("")
  const [carregando, setCarregando] = useState(editando)
  const [salvando, setSalvando] = useState(false)

  useEffect(() => {
    let ativo = true

    async function carregarDados() {
      setErro("")
      setCarregando(true)

      try {
        const { cidades: listaCidades, hotel } = await carregarDadosHotel(
          editando ? id : null
        )

        if (!ativo) {
          return
        }

        setCidades(listaCidades)

        if (hotel) {
          setNome(hotel.nome)
          setCidadeId(hotel.cidade_id)
          setEstrelas(String(hotel.estrelas))
        }
      } catch (error) {
        if (ativo) {
          setErro(
            error.message || "Não foi possível carregar os dados do formulário."
          )
        }
      } finally {
        if (ativo) {
          setCarregando(false)
        }
      }
    }

    carregarDados()

    return () => {
      ativo = false
    }
  }, [editando, id])

  async function handleSubmit(event) {
    event.preventDefault()
    setErro("")

    let payload

    try {
      payload = montarPayloadHotel({
        nome,
        cidadeId,
        estrelas,
        cidades,
      })
    } catch (error) {
      setErro(error.message)
      return
    }

    setSalvando(true)

    try {
      await salvarHotel(editando ? id : null, payload)
      navigate("/admin/hoteis")
    } catch (error) {
      setErro(error.message || "Não foi possível salvar o hotel.")
    } finally {
      setSalvando(false)
    }
  }

  if (carregando) {
    return <p role="status">Carregando dados do hotel...</p>
  }

  return (
    <div className="row justify-content-center">
      <div className="col-md-8 col-lg-6">
        <h1 className="mb-4">
          {editando ? "Editar Hotel" : "Novo Hotel"}
        </h1>

        {erro && (
          <div className="alert alert-danger" role="alert">
            {erro}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="mb-3">
            <label htmlFor="hotel-nome" className="form-label">
              Nome do hotel
            </label>

            <input
              id="hotel-nome"
              name="nome"
              type="text"
              className="form-control"
              placeholder="Digite o nome do hotel"
              maxLength={100}
              value={nome}
              onChange={(event) => setNome(event.target.value)}
              required
            />
          </div>

          <div className="mb-3">
            <label htmlFor="hotel-cidade" className="form-label">
              Cidade
            </label>

            <select
              id="hotel-cidade"
              name="cidade_id"
              className="form-select"
              value={cidadeId}
              onChange={(event) => setCidadeId(event.target.value)}
              required
            >
              <option value="">Selecione uma cidade</option>

              {cidades.map((cidade) => (
                <option key={cidade.id} value={cidade.id}>
                  {cidade.nome}
                </option>
              ))}
            </select>
          </div>

          <div className="mb-4">
            <label htmlFor="hotel-estrelas" className="form-label">
              Estrelas
            </label>

            <select
              id="hotel-estrelas"
              name="estrelas"
              className="form-select"
              value={estrelas}
              onChange={(event) => setEstrelas(event.target.value)}
              required
            >
              {OPCOES_ESTRELAS.map((quantidade) => (
                <option key={quantidade} value={quantidade}>
                  {"★".repeat(quantidade)} ({quantidade})
                </option>
              ))}
            </select>
          </div>

          <div className="d-flex gap-2">
            <button
              type="submit"
              className="btn btn-primary"
              disabled={salvando || cidades.length === 0}
            >
              {salvando
                ? "Salvando..."
                : editando
                  ? "Salvar alterações"
                  : "Salvar"}
            </button>

            <Link to="/admin/hoteis" className="btn btn-outline-secondary">
              Cancelar
            </Link>
          </div>
        </form>
      </div>
    </div>
  )
}
