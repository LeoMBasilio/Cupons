import pandas as pd
from database import db

MESES_NOMES = {
    'JAN': 1, 'FEV': 2, 'MAR': 3, 'ABR': 4, 'MAI': 5, 'JUN': 6,
    'JUL': 7, 'AGO': 8, 'SET': 9, 'OUT': 10, 'NOV': 11, 'DEZ': 12,
}

# Índices de colunas (0-based); headers na linha 7 do Excel → header_row=6
COL = {
    'nacional':          0,
    'regional':          1,
    'cod_rep_sap':       2,
    'representante':     3,
    'marca':             4,
    'cod_cliente':       5,
    'razao_social':      6,
    'lista_preco_sap':   7,
    'canal':             8,
    'subcanal':          9,
    'media_ponderada':   12,
    'meta_3pct':         13,
    'meta_5pct_outros':  16,
    'meta_5pct_stanley': 17,
    'meta_5pct_total':   18,
    'meta_10pct':        21,  # valor mínimo de ativação do cupom 10% (não é threshold de performance)
}

_COLUNAS_FLOAT = (
    'media_ponderada', 'meta_3pct', 'meta_5pct_outros',
    'meta_5pct_stanley', 'meta_5pct_total', 'meta_10pct',
)


def _extrair_mes_ano(nome_aba: str):
    partes = nome_aba.upper().split()
    mes = ano = None
    for p in partes:
        if p[:3] in MESES_NOMES:
            mes = MESES_NOMES[p[:3]]
        try:
            n = int(p)
            if 2000 <= n <= 2100:
                ano = n
        except ValueError:
            pass
    return mes, ano


def _val_str(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ''
    return str(v).strip()


def importar_planilha(caminho: str) -> dict:
    xl = pd.ExcelFile(caminho)
    nome_aba = xl.sheet_names[0]
    mes, ano = _extrair_mes_ano(nome_aba)

    if not mes or not ano:
        raise ValueError(f"Não foi possível extrair mês/ano do nome da aba '{nome_aba}'.")

    df = pd.read_excel(caminho, sheet_name=nome_aba, header=6, dtype=str)

    for col_name in _COLUNAS_FLOAT:
        df.iloc[:, COL[col_name]] = pd.to_numeric(df.iloc[:, COL[col_name]], errors='coerce').fillna(0.0)

    total_linhas = novos_clientes = atualizados = 0
    elegiveis_3 = elegiveis_5_10 = 0

    from sqlalchemy import select
    from database.db import _get_session
    from database.models import Cliente

    with _get_session() as session:
        existentes = {
            (r[0], r[1]) for r in session.execute(
                select(Cliente.cod_cliente, Cliente.marca)
            ).all()
        }

        for _, row in df.iterrows():
            cod = _val_str(row.iloc[COL['cod_cliente']])
            if not cod or cod.lower() == 'nan':
                continue

            total_linhas += 1

            dados_cliente = {
                'cod_cliente':     cod,
                'razao_social':    _val_str(row.iloc[COL['razao_social']]),
                'lista_preco_sap': _val_str(row.iloc[COL['lista_preco_sap']]),
                'canal':           _val_str(row.iloc[COL['canal']]),
                'subcanal':        _val_str(row.iloc[COL['subcanal']]),
                'representante':   _val_str(row.iloc[COL['representante']]),
                'cod_rep_sap':     _val_str(row.iloc[COL['cod_rep_sap']]),
                'regional':        _val_str(row.iloc[COL['regional']]),
                'nacional':        _val_str(row.iloc[COL['nacional']]),
                'marca':           _val_str(row.iloc[COL['marca']]),
            }

            cliente_id = db.upsert_cliente(session, dados_cliente)

            chave = (cod, dados_cliente['marca'])
            if chave not in existentes:
                novos_clientes += 1
                existentes.add(chave)
            else:
                atualizados += 1

            media = float(row.iloc[COL['media_ponderada']])
            m3    = float(row.iloc[COL['meta_3pct']])
            m5o   = float(row.iloc[COL['meta_5pct_outros']])
            m5s   = float(row.iloc[COL['meta_5pct_stanley']])
            m5t   = float(row.iloc[COL['meta_5pct_total']])
            m10   = float(row.iloc[COL['meta_10pct']])

            db.upsert_alcada(session, {
                'cliente_id':       cliente_id,
                'mes':              mes,
                'ano':              ano,
                'media_ponderada':  media,
                'meta_3pct':        m3,
                'meta_5pct_outros': m5o,
                'meta_5pct_stanley':m5s,
                'meta_5pct_total':  m5t,
                'meta_10pct':       m10,
            })

            # Elegibilidade: basta ter valor na coluna da meta
            if m3 > 0:
                elegiveis_3 += 1
            if m5t > 0:
                elegiveis_5_10 += 1

        session.commit()

    return {
        'mes':           mes,
        'ano':           ano,
        'nome_aba':      nome_aba,
        'total_linhas':  total_linhas,
        'novos_clientes':novos_clientes,
        'atualizados':   atualizados,
        'elegiveis_3':   elegiveis_3,
        'elegiveis_5':   elegiveis_5_10,   # 5% e 10% têm mesma condição de performance
        'elegiveis_10':  elegiveis_5_10,
    }
