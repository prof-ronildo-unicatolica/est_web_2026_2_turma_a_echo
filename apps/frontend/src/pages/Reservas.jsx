export default function Reservas() {
  return (
    <section className="reservas-page">
      <div className="reservas-header">
        <span className="home-section-label">HOTELARIA</span>

        <h1>Minhas Reservas</h1>

        <p>
          Consulte e acompanhe suas reservas de hospedagem.
        </p>
      </div>

      <div className="reservas-empty">
        <div className="reservas-empty-icon">🧳</div>

        <h2>Nenhuma reserva encontrada</h2>

        <p>
          Quando você realizar uma reserva, ela aparecerá aqui.
        </p>

        <a href="/hoteis" className="btn btn-primary">
          Encontrar um hotel
        </a>
      </div>
    </section>
  )
}