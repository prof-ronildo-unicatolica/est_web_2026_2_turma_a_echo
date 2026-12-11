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
| `GET` | `/api/v1/admin/auditoria` | admin | Consulta paginada dos logs operacionais no MongoDB |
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

## API de quartos (Issue #97)

As consultas são públicas. Para cadastrar, atualizar ou excluir, faça login
em `POST /api/v1/auth/login` com uma conta de administrador (`is_admin=true`)
e envie o JWT no cabeçalho `Authorization: Bearer <token>`.

| Método | Rota | Acesso | Resposta de sucesso |
| --- | --- | --- | --- |
| `POST` | `/api/v1/quartos` | Administrador | `201` com o quarto criado |
| `GET` | `/api/v1/quartos` | Público | `200` com a lista de quartos |
| `GET` | `/api/v1/quartos/{quarto_id}` | Público | `200` com o quarto |
| `PUT` | `/api/v1/quartos/{quarto_id}` | Administrador | `200` com o quarto atualizado |
| `DELETE` | `/api/v1/quartos/{quarto_id}` | Administrador | `204` com corpo vazio |

O filtro opcional `hotel_id` da listagem recebe o UUID de um hotel. Sem o
filtro, a rota lista quartos de todos os hotéis. Um hotel existente sem quartos
retorna `200` com `[]`. Um hotel inexistente retorna `404` e um UUID inválido
retorna `422`.

### Contrato de dados

- O cadastro exige `hotel_id`, `numero`, `tipo`, `preco_diaria` e `max_adultos`.
  `max_criancas` é opcional e tem valor padrão `0`. O identificador `id` é
  gerado como UUIDv4, seguindo o padrão do projeto e preservando a
  compatibilidade com Python 3.10.
- `numero` e `tipo` são textos de até 10 e 50 caracteres, respectivamente.
  A API remove espaços das extremidades e rejeita textos vazios.
- `preco_diaria` é tratado como `Decimal` e armazenado em `NUMERIC(10,2)`.
  O valor deve ser finito e estar entre zero e `99999999.99`, com até duas
  casas decimais significativas. Envie valores fracionários como strings JSON
  com ponto decimal, por exemplo `"125.30"`. Um número JSON inteiro como
  `125` também é aceito. Um número JSON fracionário sem aspas, como `125.30`,
  ou um valor de precisão excessiva, como `"125.301"`, recebe `422`. A
  resposta sempre representa o preço como string JSON.
- `max_adultos` e `max_criancas` são inteiros JSON com mínimo de `1` e `0`,
  respectivamente. O máximo de cada campo é `2147483647`.
- O `PUT` atualiza apenas os campos presentes no corpo. Campos omitidos
  preservam seus valores e campos enviados como `null` recebem `422`. Uma
  mudança de hotel ou número obedece à unicidade do par resultante. Se a
  operação falhar, nenhuma alteração do quarto é confirmada.

### Exemplos de requisições e respostas

Os exemplos usam identificadores fictícios. Substitua o UUID do hotel por
um hotel existente e use o UUID retornado no cadastro para consultar,
atualizar ou excluir o quarto.

**Cadastrar um quarto**

```http
POST /api/v1/quartos HTTP/1.1
Host: localhost:8000
Authorization: Bearer <token>
Content-Type: application/json

{
  "hotel_id": "d474e4c2-c85a-42ba-9a33-6cfa7349a3d9",
  "numero": "101",
  "tipo": "Standard",
  "preco_diaria": "125.30",
  "max_adultos": 2
}
```

Resposta `201 Created`.

```json
{
  "id": "82e38ac7-6ef4-4b6f-9871-a93a8b35873d",
  "hotel_id": "d474e4c2-c85a-42ba-9a33-6cfa7349a3d9",
  "numero": "101",
  "tipo": "Standard",
  "preco_diaria": "125.30",
  "max_adultos": 2,
  "max_criancas": 0
}
```

**Listar por hotel**

```http
GET /api/v1/quartos?hotel_id=d474e4c2-c85a-42ba-9a33-6cfa7349a3d9 HTTP/1.1
Host: localhost:8000
```

Resposta `200 OK`.

```json
[
  {
    "id": "82e38ac7-6ef4-4b6f-9871-a93a8b35873d",
    "hotel_id": "d474e4c2-c85a-42ba-9a33-6cfa7349a3d9",
    "numero": "101",
    "tipo": "Standard",
    "preco_diaria": "125.30",
    "max_adultos": 2,
    "max_criancas": 0
  }
]
```

**Consultar um quarto**

```http
GET /api/v1/quartos/82e38ac7-6ef4-4b6f-9871-a93a8b35873d HTTP/1.1
Host: localhost:8000
```

Resposta `200 OK` com um objeto JSON no mesmo formato da resposta do cadastro.

**Alterar apenas o preço e a capacidade de crianças**

```http
PUT /api/v1/quartos/82e38ac7-6ef4-4b6f-9871-a93a8b35873d HTTP/1.1
Host: localhost:8000
Authorization: Bearer <token>
Content-Type: application/json

{
  "preco_diaria": "149.90",
  "max_criancas": 1
}
```

Resposta `200 OK`.

```json
{
  "id": "82e38ac7-6ef4-4b6f-9871-a93a8b35873d",
  "hotel_id": "d474e4c2-c85a-42ba-9a33-6cfa7349a3d9",
  "numero": "101",
  "tipo": "Standard",
  "preco_diaria": "149.90",
  "max_adultos": 2,
  "max_criancas": 1
}
```

**Excluir um quarto**

```http
DELETE /api/v1/quartos/82e38ac7-6ef4-4b6f-9871-a93a8b35873d HTTP/1.1
Host: localhost:8000
Authorization: Bearer <token>
```

Resposta `204 No Content`, com corpo vazio.

### Respostas de erro

| Código | Quando ocorre |
| --- | --- |
| `401` | JWT inválido, expirado ou sem usuário válido. A resposta inclui `WWW-Authenticate: Bearer`. |
| `403` | Credencial Bearer ausente ou usuário autenticado sem perfil de administrador. |
| `404` | O quarto solicitado ou o hotel indicado no cadastro, filtro ou atualização não existe. |
| `409` | O número de quarto já existe no mesmo hotel. |
| `422` | O corpo, o identificador na rota ou o filtro é inválido. |

Exemplo de resposta `409 Conflict`.

```json
{
  "detail": "Já existe um quarto com esse número no hotel."
}
```

### Integridade e verificação

A chave estrangeira `quartos.hotel_id` referencia `hoteis.id` com
`ON DELETE CASCADE`. Excluir um hotel remove seus quartos. O banco
exige os campos da tabela e aplica as restrições de preço, capacidade,
textos preenchidos e unicidade de `(hotel_id, numero)`. Hotéis diferentes
podem usar o mesmo número de quarto.

A Issue #97 adicionou 81 casos de teste, com 413 testes aprovados na suíte
completa e Ruff aprovado. A migração `cae9f513d2a4` teve o upgrade e o
downgrade validados em um PostgreSQL 16 descartável. O conflito de
unicidade foi simulado com uma violação real da restrição no SQLite.
Transações concorrentes reais no PostgreSQL ficaram fora dessa validação.

Frontend, disponibilidade por período, reservas e sincronização com
MongoDB ficam fora do escopo da Issue #97.

---

## Consulta administrativa de auditoria

`GET /api/v1/admin/auditoria` permite que administradores consultem os logs
operacionais já gravados na coleção `logs_auditoria` do MongoDB. A rota é
exclusivamente de leitura. Envie o JWT obtido em `POST /api/v1/auth/login`
no cabeçalho `Authorization: Bearer <token>`. O controle por perfil (RBAC)
exige uma conta com `is_admin=True` antes de acessar o MongoDB.

### Parâmetros de consulta

| Parâmetro | Padrão | Regra |
| --- | --- | --- |
| `pagina` | `1` | Inteiro a partir de 1. O deslocamento `(pagina - 1) × limite` deve caber em um inteiro de 64 bits com sinal. |
| `limite` | `20` | Inteiro de 1 a 100 registros por página. |
| `evento` | Sem filtro | Nome exato do evento, com distinção entre maiúsculas e minúsculas. O valor é tratado como texto literal. |
| `data_inicio` | Sem limite inicial | Instante inicial inclusivo, com fuso horário. |
| `data_fim` | Sem limite final | Instante final inclusivo, com fuso horário. |

Os filtros podem ser usados juntos ou separadamente. Quando ambas as datas
são informadas, o início deve ser anterior ou igual ao fim. Use ISO 8601 com
`Z` ou deslocamento explícito, como `-03:00`. O serviço converte os limites
para UTC antes da consulta. O worker armazena timestamps como texto ISO 8601
com o sufixo `+00:00` e até seis casas decimais para os microssegundos.
Os registros são ordenados por `timestamp` do mais recente ao mais antigo,
com `_id` decrescente como desempate.

### Exemplos

Consulta com a paginação padrão e consulta filtrada por evento e período, com
um token de administrador do ambiente local em `TOKEN_ADMIN`.

```bash
curl -H "Authorization: Bearer ${TOKEN_ADMIN}" \
  http://localhost:8000/api/v1/admin/auditoria

curl --get http://localhost:8000/api/v1/admin/auditoria \
  -H "Authorization: Bearer ${TOKEN_ADMIN}" \
  --data-urlencode "pagina=1" \
  --data-urlencode "limite=10" \
  --data-urlencode "evento=disciplina.criada" \
  --data-urlencode "data_inicio=2026-12-09T09:00:00-03:00" \
  --data-urlencode "data_fim=2026-12-09T13:00:00Z"
```

Resposta HTTP 200 da consulta filtrada, com dados fictícios.

```json
{
  "registros": [
    {
      "_id": "6756cf39e3fc9819bc650001",
      "evento": "disciplina.criada",
      "timestamp": "2026-12-09T12:30:00.123456+00:00",
      "disciplina_id": "7",
      "nome": "Redes de Computadores",
      "ano": 2026,
      "semestre": 2,
      "professor_id": "3"
    }
  ],
  "pagina": 1,
  "limite": 10,
  "total": 1,
  "total_paginas": 1
}
```

`total` conta os registros que atendem aos filtros. Uma página além do
último resultado retorna `registros: []` e mantém os totais da consulta.
Sem registros correspondentes, `total` e `total_paginas` são zero.

### Respostas HTTP

| Código | Comportamento |
| --- | --- |
| `200` | Retorna os registros e os metadados de paginação, inclusive quando a página está vazia. |
| `401` | JWT inválido, expirado ou sem usuário válido. A resposta inclui `WWW-Authenticate: Bearer`. |
| `403` | Credencial Bearer ausente ou usuário autenticado sem perfil de administrador. |
| `422` | Parâmetro inválido, como limite acima de 100, evento vazio, data sem fuso ou intervalo invertido. |
| `503` | A consulta ao MongoDB falhou. A resposta contém apenas a mensagem genérica abaixo. |

```json
{
  "detail": "Logs de auditoria temporariamente indisponíveis."
}
```

### Proteção dos dados e limites

O MongoDB recebe uma projeção explícita dos campos permitidos. A resposta
converte `ObjectId` em texto e preenche os campos de disciplina somente para
`disciplina.criada`. Em outros eventos, esses campos aparecem como `null`.
Payloads arbitrários, tokens, hashes de senha e detalhes de conexão ficam
fora da resposta. Os erros de validação omitem os valores submetidos.

Campos ausentes ou com tipo inválido aparecem como `null`. Um timestamp
legado fora do formato do worker pode cair no intervalo pela comparação
textual e aparecer como `null` na resposta. A contagem e a leitura da página
são operações separadas. Gravações simultâneas do worker podem causar uma
diferença temporária entre os totais e os registros retornados.

Os testes do serviço e do endpoint usam dublês do MongoDB. O escopo cobre a
consulta aos logs existentes. O fluxo completo de auditoria de mudanças de
status de reservas previsto no RFO11 fica fora desta entrega.

A Issue #94 faz parte da Sprint 10 (Aula 12) e atende à consulta prevista no
UC11 — Monitorar Trilha de Auditoria. O acesso administrativo segue o
RFO02 e a resposta `503` para falhas do MongoDB aplica o RNFO06.
[Issue #94](https://github.com/prof-ronildo-unicatolica/est_web_2026_2_turma_a_echo/issues/94)
· [Roadmap da Sprint 10](https://github.com/prof-ronildo-unicatolica/estagio-desenvolvimento-web/blob/main/docs/01_planejamento_metodologia/roadmap_sprints.md#sprint-10--cruds-admin-restantes-e-auditoria-aula-12)
· [Requisitos e casos de uso](https://github.com/prof-ronildo-unicatolica/estagio-desenvolvimento-web/blob/main/docs/02_engenharia_software/requisitos_casos_uso.md).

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
