# Dashboard de Controle de Cupons SBD

Aplicativo desktop para gerenciar solicitações de cupons comerciais das marcas **SBD** e **Irwin**, substituindo o processo manual por um fluxo centralizado: importação de planilha → verificação de elegibilidade → envio de e-mail ao gestor → rastreamento do status do cupom.

---

## Funcionalidades

| Tela | O que faz |
|---|---|
| **Importar Planilha** | Lê o `.xlsx` mensal, salva clientes e metas no banco, exibe resumo de elegíveis |
| **Elegíveis** | Lista os clientes com meta no mês, indica quais cupons estão disponíveis (3%, 5%, 10%) |
| **Histórico** | Rastreia todas as solicitações com status e permite registrar código do cupom, OC e marcação de uso |
| **Configurações** | Gerencia conta de envio (Gmail + senha de app) e e-mails dos gestores por marca/percentual |

**Regras de elegibilidade:**
- **3%** → `meta_3pct > 0`
- **5%** → `meta_5pct_total > 0`
- **10%** → `meta_5pct_total > 0` (elegibilidade) + valor negociado ≥ `meta_10pct` (ativação)

**Cupons complementares:** a partir do segundo pedido no mesmo mês para o mesmo cliente/percentual, o e-mail é automaticamente identificado como cupom complementar, alterando a frase de solicitação.

---

## Stack

- **Python 3.14**
- **PyQt6** — interface gráfica desktop
- **SQLAlchemy 2.0** + **SQLite** — banco de dados local
- **pandas** — leitura e parsing da planilha Excel
- **APScheduler** — job em background (marca solicitações como "Pendente" após 24h sem retorno)
- **smtplib** — envio de e-mail via Gmail SMTP SSL

---

## Estrutura do projeto

```
cupons/
├── main.py                   # Ponto de entrada
├── cupons.db                 # Banco SQLite (gerado automaticamente)
├── database/
│   ├── models.py             # ORM: Cliente, AlcadaMensal, SolicitacaoCupom, ConfigEmail, ConfigRemetente
│   ├── db.py                 # Funções de acesso ao banco
│   └── schema.sql            # Schema de referência
├── services/
│   ├── importacao.py         # Leitura e parsing da planilha .xlsx
│   ├── email_service.py      # Montagem e envio de e-mails
│   └── scheduler.py         # Job automático de atualização de status
└── ui/
    ├── main_window.py        # Janela principal (QTabWidget)
    ├── tela_importacao.py    # Aba de importação
    ├── tela_elegiveis.py     # Aba de elegíveis
    ├── tela_formulario.py    # Dialog de solicitação de cupom
    ├── tela_historico.py     # Aba de histórico
    ├── tela_config.py        # Aba de configurações
    └── estilos.py            # Tema visual (cores, QSS)
```

---

## Pré-requisitos

- Python 3.14+
- Dependências:

```bash
pip install PyQt6 sqlalchemy pandas openpyxl apscheduler
```

---

## Como executar

```bash
cd cupons
python main.py
```

O banco de dados `cupons.db` é criado automaticamente na primeira execução.

---

## Configuração inicial

1. Acesse a aba **Configurações**
2. Em **Conta de E-mail**, preencha:
   - **Nome exibido** — aparece no campo "De:" do e-mail
   - **Gmail** — conta remetente (`seu@gmail.com`)
   - **Senha de app** — [gere em myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) (não é a senha normal da conta)
3. Em **E-mails dos Gestores**, cadastre o e-mail do gestor para cada combinação Marca + Percentual

---

## Formato da planilha

A planilha `.xlsx` deve ter:
- **Cabeçalhos na linha 7** (índice 6 para o pandas)
- **Nome da aba** contendo mês e ano (ex: `MAI 2026`, `MAIO26`, `Mai 2026`)

| Coluna (0-based) | Campo |
|---|---|
| 0 | Nacional |
| 1 | Regional |
| 2 | Cód Rep SAP |
| 3 | Representante |
| 4 | Marca |
| 5 | Cód Cliente |
| 6 | Razão Social |
| 7 | Lista de Preço SAP |
| 8 | Canal |
| 9 | Subcanal |
| 12 | Média Ponderada |
| 13 | Meta 3% |
| 16 | Meta 5% Outros |
| 17 | Meta 5% Stanley |
| 18 | Meta 5% Total |
| 21 | Meta 10% (valor mínimo de ativação) |

Clientes com a mesma marca são identificados pela chave `(cod_cliente, marca)` — um mesmo cliente pode ter registros independentes para SBD e Irwin.

---

## Status das solicitações

| Status | Quando ocorre |
|---|---|
| **Enviado** | Imediatamente após o envio do e-mail |
| **Pendente** | Automaticamente após 24h sem retorno do gestor |
| **Cupom recebido** | Registrado manualmente no histórico |
| **OC vinculada** | Registrado manualmente no histórico |
| **Usado** | Marcado manualmente; encerra o ciclo da solicitação |
