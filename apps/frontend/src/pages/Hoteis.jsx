import HoteisReais from "../components/HoteisReais"

export default function Hoteis() {
  return (
    <section className="hotels-page">
      <div className="hotels-header">
        <span className="home-section-label">
          HOSPEDAGEM
        </span>

        <h1>Encontre seu hotel</h1>

        <p>
          Pesquise hotéis reais por cidade e encontre a hospedagem ideal
          para sua viagem.
        </p>
      </div>

      <HoteisReais />
    </section>
  )
}