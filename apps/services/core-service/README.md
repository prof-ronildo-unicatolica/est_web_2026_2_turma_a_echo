# Core Service - Backend (FastAPI + PostgreSQL + MongoDB)

Este diretório contém o **Core Service**, a API principal do Sistema de Reservas de Rede Hoteleira, desenvolvida em **FastAPI** (Python).

Atualmente, o projeto inclui a modelagem relacional do domínio hoteleiro (`Cidade` 1:N `Hotel`), autenticação JWT com controle de acesso por perfil (RBAC) e a estrutura institucional de apresentação da equipe (`Echo`) em bancos relacional (PostgreSQL via SQLAlchemy e Alembic) e NoSQL (MongoDB via Motor).

---

## Tecnologias e Dependências

* **Framework Web**: [FastAPI](https://fastapi.tiangolo.com/) (assíncrono e de alto desempenho).
* **Banco de Dados Relacional**: PostgreSQL (gerenciado via SQLAlchemy ORM).
* **Versionamento de Banco**: Alembic (gerencia migrações e seeds).
* **Banco de Dados NoSQL**: MongoDB (acessado assincronamente através da biblioteca Motor).
* **Validação de Dados**: Pydantic e Pydantic Settings (carrega variáveis do `.env`).
* **Segurança/Criptografia**: bcrypt (hash de senhas) e PyJWT (tokens de acesso).

---

## Arquitetura da Trilha Cidade e Hotel (Relação 1:N)

A modelagem entre `Cidade` e `Hotel` implementa um relacionamento **1:N (Um-para-Muitos)**:

1. **Models (`app/models/hotel.py`)**:
   * Uma `Cidade` possui vários hotéis (`hoteis: Mapped[List["Hotel"]] = relationship(..., back_populates="cidade")`).
   * A chave estrangeira (`cidade_id`) reside do lado **N** (na tabela `hoteis`, apontando para `cidades.id` com `ondelete="CASCADE"`).
2. **Schemas Assimétricos (`app/schemas/hotel.py`)**:
   * **Entrada (`HotelCreateSchema`)**: recebe apenas `cidade_id: UUID`, `nome: str` e `estrelas: int` (1 a 5), evitando ambiguidade entre referenciar uma cidade existente ou criar outra.
   * **Saída (`HotelResponseSchema`)**: devolve o objeto `cidade: CidadeResponseSchema` aninhado, permitindo que o frontend exiba o nome da cidade sem requisições adicionais.
3. **Repositories (`app/repositories/hotel_repository.py`)**:
   * Utiliza `joinedload(Hotel.cidade)` nas consultas para eliminar o problema de *N+1 queries* ao listar hotéis.
4. **Services (`app/services/cidade_service.py` e `hotel_service.py`)**:
   * Concentram as regras de negócio (normalização de espaços, unicidade do nome de cidade e validação de existência da cidade antes de criar ou atualizar um hotel).

---

## Como Executar o Backend Localmente

### 1. Pré-requisitos
Certifique-se de que os containers do banco de dados estejam rodando na raiz do projeto:
```bash
# Na raiz do monorepo:
docker compose up -d
```

### 2. Configurar o Arquivo de Variáveis (.env)
Duplique o arquivo de modelo `env_example` com o nome `.env`:
* **Linux/macOS**: `cp env_example .env`
* **Windows (PowerShell)**: `copy env_example .env`

---

### 3. Instalação e Execução

#### Opção A: Com Virtualenv Padrão (`venv`)
1. **Criar e Ativar Ambiente Virtual**:
   * No Linux/macOS:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   * No Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
2. **Instalar Dependências**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
3. **Rodar Migrações e Seeds (Alembic)**:
   ```bash
   alembic upgrade head
   ```
4. **Executar o Servidor**:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

---

#### Opção B: Com Poetry
1. **Instalar e Ativar Ambiente**:
   ```bash
   poetry config virtualenvs.in-project true
   poetry install
   poetry shell
   ```
2. **Rodar Migrações e Seeds (Alembic)**:
   ```bash
   poetry run alembic upgrade head
   ```
3. **Executar o Servidor**:
   ```bash
   poetry run uvicorn app.main:app --reload --port 8000
   ```

---

## Rotas Disponíveis (Endpoints)

Após iniciar o servidor, acesse a documentação interativa oficial do Swagger em **`http://localhost:8000/docs`**.

| Método | Rota | Acesso | O que faz |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | público | Boas-vindas |
| `GET` | `/api/v1/health` | público | Testa PostgreSQL e MongoDB (503 se algum cair) |
| `GET` | `/api/v1/sobre` | público | Equipe, professor, disciplinas e stacks |
| `GET` | `/api/v1/sobre/stacks` | público | Lista as stacks tecnológicas e linguagens |
| `POST` | `/api/v1/auth/register` | público | Cadastra usuário comum |
| `POST` | `/api/v1/auth/login` | público | Devolve o JWT |
| `GET` | `/api/v1/auth/me` | autenticado | Perfil do usuário do token |
| `POST` / `GET` | `/api/v1/cidades` | público | Cria e lista cidades |
| `GET` | `/api/v1/cidades/{id}` | público | Busca uma cidade pelo identificador |
| `GET` | `/api/v1/hoteis?cidade_id=` | público | Lista hotéis com a cidade aninhada, com filtro opcional |
| `GET` | `/api/v1/hoteis/{id}` | público | Busca um hotel pelo identificador |
| `POST` / `PUT` / `DELETE` | `/api/v1/hoteis` | admin | Cria, altera e exclui hotéis |

### Senhas de contas existentes

Cadastro e login aceitam senhas de 1 a 72 bytes em UTF-8 e preservam os espaços.
Os hashes existentes são mantidos. Senhas vazias ou acima do limite que eram aceitas
anteriormente recebem HTTP 401 e precisam ser redefinidas para voltar a autenticar.

---

## Motor de precificação de reservas

`app.services.reserva_service.calcular_preco_reserva` recebe os dados da
estadia, os preços do quarto e dos serviços e as opções selecionadas.
Devolve um `CalculoPrecoReserva` com a quantidade de noites, os valores
por componente, os serviços na ordem recebida, o subtotal, o desconto e o
total. O motor é independente da API e do banco de dados.

| Componente | Regra de cálculo |
| --- | --- |
| Diárias (RFO08) | Soma das noites do check-in até a véspera do checkout. Cada noite custa o preço-base do quarto vezes o fator da temporada vigente, ou o preço-base em datas sem temporada. |
| Adultos extras e crianças (RFO07) | Adultos extras × tarifa do adulto extra × noites. Crianças de 6 a 12 anos × 50% dessa tarifa × noites. A tarifa por hóspede é fixa durante a estadia. |
| Bebês e capacidade (RFO07) | Bebês de 0 a 5 anos são gratuitos e ficam fora da capacidade de crianças. Há pelo menos um adulto. Os adultos extras fazem parte do total de adultos e os limites informados são aplicados aos respectivos totais. |
| Early Check-in (RFO09) | Cobrança única de 30% do preço da primeira noite, incluindo o fator de temporada dessa noite. |
| Late Checkout (RFO09) | Cobrança única de 30% do preço da última noite cobrada, incluindo o fator de temporada dessa noite. Os dois opcionais podem ser selecionados juntos. |
| Serviços adicionais (UC16) | Preço unitário × quantidade contratada para cada serviço. A quantidade representa a contratação na estadia. |
| Tipo de tarifa (RFO10) | `Reembolsavel` mantém o subtotal. `Nao Reembolsavel` deduz 10% da soma de diárias, hóspedes, opcionais e serviços. |

As bases dos dois opcionais, a cobrança por hóspede a cada noite e a
incidência do desconto sobre todos os componentes são decisões do motor
para os pontos que a documentação deixa em aberto. O multiplicador de
temporada incide sobre o preço-base do quarto. O início e o fim da
temporada são inclusivos e podem coincidir. Na ausência de precedência
documentada, qualquer sobreposição no calendário informado gera
`ValueError`, inclusive fora da estadia.

### Valores, validação e arredondamento

Preços são `Decimal` finitos e não negativos. O multiplicador é
`Decimal` finito e positivo. Datas devem ser `date` sem horário, com
checkout posterior ao check-in. As quantidades são inteiras e as de serviços
contratados começam em um. As opções de horário são booleanas. Temporadas
e serviços são fornecidos como iteráveis dos respectivos objetos de
domínio. O tipo de tarifa aceita `TipoTarifa` ou os valores textuais da
modelagem.

O demonstrativo mantém os valores intermediários sem arredondamento a
centavos. O cálculo usa um contexto local de 64 dígitos significativos e
rejeita operações intermediárias que perderiam precisão. Depois do desconto,
aplica `ROUND_HALF_UP` para obter `total` com duas casas. Por exemplo,
`0.005` vira `0.01`. Um resultado acima de `99.999.999,99` a centavos
gera `ValueError`, garantindo a faixa de `NUMERIC(10,2)` para o total.

### Exemplos

```python
from datetime import date
from decimal import Decimal

from app.services.reserva_service import (
    ServicoAdicional,
    TarifaTemporada,
    TipoTarifa,
    calcular_preco_reserva,
)

simples = calcular_preco_reserva(
    checkin=date(2026, 12, 7),
    checkout=date(2026, 12, 9),
    preco_diaria=Decimal("100.00"),
    quantidade_adultos=1,
    tarifa_adulto_extra=Decimal("0.00"),
)
assert simples.total == Decimal("200.00")

com_opcionais = calcular_preco_reserva(
    checkin=date(2026, 12, 7),
    checkout=date(2026, 12, 9),
    preco_diaria=Decimal("120.00"),
    quantidade_adultos=2,
    quantidade_adultos_extras=1,
    quantidade_criancas=1,
    quantidade_bebes=1,
    max_adultos=2,
    max_criancas=1,
    tarifa_adulto_extra=Decimal("31.25"),
    tarifas_temporada=[
        TarifaTemporada(date(2026, 12, 7), date(2026, 12, 7), Decimal("1.50")),
        TarifaTemporada(date(2026, 12, 8), date(2026, 12, 8), Decimal("0.80")),
    ],
    early_checkin=True,
    late_checkout=True,
    servicos_adicionais=[
        ServicoAdicional("Translado", Decimal("19.99"), 2),
        ServicoAdicional("Café da manhã", Decimal("15.00"), 1),
    ],
    tarifa_tipo=TipoTarifa.NAO_REEMBOLSAVEL,
)
assert com_opcionais.subtotal == Decimal("507.53")
assert com_opcionais.desconto == Decimal("50.753")
assert com_opcionais.total == Decimal("456.78")
```

### Integração com reservas

A camada que chama o motor deve buscar os preços e a capacidade do quarto,
selecionar as temporadas aplicáveis ao hotel, resolver os serviços pelo
catálogo e informar em `quantidade_adultos_extras` quantos adultos excedem
a ocupação incluída no preço do quarto. As idades devem chegar classificadas
nas quantidades de crianças e bebês. Os limites de capacidade são opcionais na função e devem
ser fornecidos ao precificar um quarto cadastrado. Na persistência,
`valor_total` recebe `resultado.total`. Cabe à integração preservar os
identificadores do catálogo e definir como persistir cada item do
demonstrativo. A confirmação de disponibilidade, a persistência, o
pagamento e as multas de cancelamento pertencem ao fluxo de reservas.

Requisitos e limites do esquema. [RFO07–RFO10, RNFO07 e UC16](https://github.com/prof-ronildo-unicatolica/estagio-desenvolvimento-web/blob/main/docs/02_engenharia_software/requisitos_casos_uso.md)
· [Modelagem PostgreSQL](https://github.com/prof-ronildo-unicatolica/estagio-desenvolvimento-web/blob/main/docs/03_arquitetura_tecnica/modelagem_dados_postgres.md)
· [Roadmap da Sprint 5](https://github.com/prof-ronildo-unicatolica/estagio-desenvolvimento-web/blob/main/docs/01_planejamento_metodologia/roadmap_sprints.md#sprint-5--motor-de-precifica%C3%A7%C3%A3o-aula-06).

---

## Testes e Lint

Os testes usam SQLite em memória e dublês para MongoDB e RabbitMQ: não precisam de nenhum serviço externo em execução.
As variáveis obrigatórias do `Settings` precisam existir (o `.env` local basta).

```bash
pytest -q                            # suíte inteira
pytest tests/test_hotel_service.py -q # módulo específico
ruff check .                         # verificação estática de lint
ruff format --check .                # verificação de formatação
```

O CI (`.github/workflows/ci.yml`) roda `ruff check` e `pytest` em todo PR para a `develop`.

---

## Estrutura de Diretórios Interna

```text
├── alembic/                  # Configurações e scripts de migração do banco relacional
│   └── versions/             # Histórico de alterações e migrações (001, 002, 003)
├── app/
│   ├── api/
│   │   ├── deps.py           # Dependências de autenticação e autorização (RBAC)
│   │   └── v1/               # Controladores e Rotas da API (auth, cidades, health, hoteis, sobre)
│   ├── core/
│   │   ├── config.py         # Variáveis e configurações obtidas do .env
│   │   ├── database.py       # Gerenciamento de conexões com Postgres e MongoDB
│   │   ├── security.py       # Hash bcrypt e emissão/validação de tokens JWT
│   │   ├── seed_mongo.py     # Script de inicialização de usuários no MongoDB
│   │   └── seed_postgres.py  # Script idempotente de seed para PostgreSQL
│   ├── models/               # Modelos ORM SQLAlchemy (Cidade, Hotel, Usuario, Tutorial)
│   ├── schemas/              # Schemas Pydantic de entrada e saída
│   ├── repositories/         # Camada de acesso a dados (queries SQLAlchemy)
│   ├── services/             # Regras de negócio (Auth, Cidade, Hotel, Tutorial)
│   └── main.py               # Inicializador do app FastAPI e eventos de ciclo de vida
├── tests/                    # Suíte de testes unitários e de integração (pytest)
├── env_example               # Template visível de variáveis de ambiente
├── pyproject.toml            # Arquivo de dependências e configuração do Poetry/Pytest/Ruff
└── requirements.txt          # Dependências fixadas sincronizadas com o poetry.lock
```
