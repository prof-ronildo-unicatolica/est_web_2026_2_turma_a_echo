export default function Reservas() {
  return (
    <div className="reservas-page">
      <div className="reservas-header">
        <span className="home-section-label">RESERVAS</span>

        <h1>Minhas Reservas</h1>

        <p>
          Consulte e acompanhe suas reservas de hospedagem.
        </p>
      </div>

      <div className="reservas-card">
        <div className="reservas-empty">
          <div className="reservas-empty-icon">🏨</div>

          <h2>Nenhuma reserva encontrada</h2>

          <p>
            Suas reservas aparecerão aqui quando você realizar
            uma hospedagem.
          </p>
        </div>
      </div>
    </div>
  )
}