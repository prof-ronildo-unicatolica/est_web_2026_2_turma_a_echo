export default function Admin() {
  return (
    <section className="admin-page">
      <div className="admin-hero">
        <span className="home-section-label">ADMINISTRAÇÃO</span>

        <h1>Área Administrativa</h1>

        <p>
          Gerencie os recursos do sistema de reservas de forma simples e
          organizada.
        </p>
      </div>

      <div className="admin-options">
        <div className="card admin-option-card">
          <div className="admin-option-icon">🏨</div>

          <h2>Hotéis</h2>

          <p>
            Consulte e gerencie os hotéis cadastrados no sistema.
          </p>

          <a
            href="/admin/hoteis"
            className="btn btn-primary"
          >
            Gerenciar hotéis
          </a>
        </div>
      </div>
    </section>
  )
}