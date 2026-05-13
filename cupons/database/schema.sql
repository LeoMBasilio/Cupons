CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cod_cliente TEXT NOT NULL UNIQUE,
    razao_social TEXT NOT NULL,
    lista_preco_sap TEXT,
    canal TEXT,
    subcanal TEXT,
    representante TEXT,
    cod_rep_sap TEXT,
    regional TEXT,
    nacional TEXT,
    marca TEXT,
    criado_em DATE DEFAULT (date('now'))
);

CREATE TABLE IF NOT EXISTS alcadas_mensais (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    mes INTEGER NOT NULL,
    ano INTEGER NOT NULL,
    media_ponderada REAL DEFAULT 0,
    meta_3pct REAL DEFAULT 0,
    meta_5pct_outros REAL DEFAULT 0,
    meta_5pct_stanley REAL DEFAULT 0,
    meta_5pct_total REAL DEFAULT 0,
    meta_10pct REAL DEFAULT 0,
    atualizado_em DATE DEFAULT (date('now')),
    UNIQUE(cliente_id, mes, ano)
);

CREATE TABLE IF NOT EXISTS solicitacoes_cupom (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    alcada_id INTEGER NOT NULL REFERENCES alcadas_mensais(id),
    percentual INTEGER NOT NULL CHECK(percentual IN (3, 5, 10)),
    valor_negociado REAL,
    status TEXT NOT NULL DEFAULT 'Enviado',
    cod_cupom TEXT,
    numero_oc TEXT,
    solicitado_em DATETIME DEFAULT (datetime('now')),
    cupom_recebido_em DATETIME,
    oc_vinculada_em DATETIME,
    usado_em DATETIME
);

CREATE TABLE IF NOT EXISTS config_emails (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    marca TEXT NOT NULL,
    percentual INTEGER NOT NULL CHECK(percentual IN (3, 5, 10)),
    email_gestor TEXT NOT NULL,
    UNIQUE(marca, percentual)
);

CREATE TABLE IF NOT EXISTS config_remetente (
    id INTEGER PRIMARY KEY CHECK(id = 1),
    email TEXT NOT NULL,
    app_password TEXT NOT NULL
);
