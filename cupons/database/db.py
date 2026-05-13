import os
from datetime import datetime, date

from sqlalchemy import create_engine, select, func, or_, and_, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from database.models import (
    Base, Cliente, AlcadaMensal, SolicitacaoCupom, ConfigEmail, ConfigRemetente
)

_DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'cupons.db')
_ENGINE = create_engine(f'sqlite:///{_DB_PATH}', connect_args={'check_same_thread': False})
_SessionFactory = sessionmaker(bind=_ENGINE, expire_on_commit=False)


def _get_session() -> Session:
    return _SessionFactory()


def init_db():
    # Ativa foreign keys em cada conexão nova
    from sqlalchemy import event as sa_event
    @sa_event.listens_for(_ENGINE, 'connect')
    def set_fk(conn, _):
        conn.execute('PRAGMA foreign_keys=ON')

    Base.metadata.create_all(_ENGINE)


# ---------- clientes ----------

def upsert_cliente(session: Session, dados: dict) -> int:
    stmt = sqlite_insert(Cliente).values(**dados)
    stmt = stmt.on_conflict_do_update(
        index_elements=['cod_cliente', 'marca'],
        set_={k: stmt.excluded[k] for k in dados if k not in ('cod_cliente', 'marca')},
    )
    session.execute(stmt)
    cliente_id = session.execute(
        select(Cliente.id).where(
            Cliente.cod_cliente == dados['cod_cliente'],
            Cliente.marca == dados['marca'],
        )
    ).scalar_one()
    return cliente_id


# ---------- alcadas_mensais ----------

def upsert_alcada(session: Session, dados: dict) -> int:
    stmt = sqlite_insert(AlcadaMensal).values(**dados)
    stmt = stmt.on_conflict_do_update(
        index_elements=['cliente_id', 'mes', 'ano'],
        set_={k: stmt.excluded[k] for k in dados
              if k not in ('cliente_id', 'mes', 'ano')},
    )
    session.execute(stmt)
    alcada_id = session.execute(
        select(AlcadaMensal.id).where(
            AlcadaMensal.cliente_id == dados['cliente_id'],
            AlcadaMensal.mes == dados['mes'],
            AlcadaMensal.ano == dados['ano'],
        )
    ).scalar_one()
    return alcada_id


# ---------- elegíveis ----------
# Regras de elegibilidade:
#   3%  → meta_3pct > 0  (basta ter valor na coluna)
#   5%  → meta_5pct_total > 0
#   10% → meta_5pct_total > 0 (mesmo nível que 5%)
#          meta_10pct = valor MÍNIMO de ativação do cupom (valida no formulário)

def _nivel_case():
    """Expressão SQL que retorna o nível máximo de elegibilidade."""
    from sqlalchemy import case
    return case(
        (AlcadaMensal.meta_5pct_total > 0, '10'),
        (AlcadaMensal.meta_3pct > 0, '3'),
        else_=None,
    ).label('nivel_elegivel')


def get_elegiveis(mes: int, ano: int, filtros: dict = None) -> list[dict]:
    with _get_session() as session:
        nivel = _nivel_case()

        elegivel_cond = or_(
            AlcadaMensal.meta_3pct > 0,
            AlcadaMensal.meta_5pct_total > 0,
        )

        stmt = (
            select(
                Cliente.id.label('cliente_id'),
                Cliente.cod_cliente, Cliente.razao_social, Cliente.marca,
                Cliente.regional, Cliente.representante, Cliente.canal,
                Cliente.subcanal, Cliente.lista_preco_sap, Cliente.cod_rep_sap,
                Cliente.nacional,
                AlcadaMensal.id.label('alcada_id'),
                AlcadaMensal.media_ponderada, AlcadaMensal.meta_3pct,
                AlcadaMensal.meta_5pct_total, AlcadaMensal.meta_10pct,
                AlcadaMensal.meta_5pct_outros, AlcadaMensal.meta_5pct_stanley,
                AlcadaMensal.mes, AlcadaMensal.ano,
                nivel,
            )
            .join(AlcadaMensal, AlcadaMensal.cliente_id == Cliente.id)
            .where(AlcadaMensal.mes == mes, AlcadaMensal.ano == ano)
            .where(elegivel_cond)
        )

        if filtros:
            if filtros.get('marca'):
                stmt = stmt.where(func.lower(Cliente.marca) == filtros['marca'].lower())
            if filtros.get('regional'):
                stmt = stmt.where(Cliente.regional == filtros['regional'])
            if filtros.get('representante'):
                stmt = stmt.where(Cliente.representante == filtros['representante'])
            if filtros.get('percentual'):
                p = int(filtros['percentual'])
                if p == 3:
                    stmt = stmt.where(AlcadaMensal.meta_3pct > 0)
                elif p in (5, 10):
                    stmt = stmt.where(AlcadaMensal.meta_5pct_total > 0)
            if filtros.get('busca'):
                b = f"%{filtros['busca']}%"
                stmt = stmt.where(or_(
                    Cliente.razao_social.ilike(b),
                    Cliente.cod_cliente.ilike(b),
                ))

        stmt = stmt.order_by(Cliente.razao_social)
        rows = session.execute(stmt).mappings().all()
        return [dict(r) for r in rows]


def get_meses_disponiveis() -> list[dict]:
    with _get_session() as session:
        rows = session.execute(
            select(AlcadaMensal.mes, AlcadaMensal.ano)
            .distinct()
            .order_by(AlcadaMensal.ano.desc(), AlcadaMensal.mes.desc())
        ).all()
        return [{'mes': r.mes, 'ano': r.ano} for r in rows]


def get_filtros_disponiveis(mes: int, ano: int) -> tuple[list, list, list]:
    with _get_session() as session:
        marcas = [r[0] for r in session.execute(
            select(Cliente.marca).distinct().where(Cliente.marca.isnot(None)).order_by(Cliente.marca)
        ).all()]

        base = (
            select(Cliente)
            .join(AlcadaMensal, AlcadaMensal.cliente_id == Cliente.id)
            .where(AlcadaMensal.mes == mes, AlcadaMensal.ano == ano)
        )
        regionais = [r[0] for r in session.execute(
            select(Cliente.regional).distinct()
            .join(AlcadaMensal, AlcadaMensal.cliente_id == Cliente.id)
            .where(AlcadaMensal.mes == mes, AlcadaMensal.ano == ano)
            .where(Cliente.regional.isnot(None))
            .order_by(Cliente.regional)
        ).all()]

        reps = [r[0] for r in session.execute(
            select(Cliente.representante).distinct()
            .join(AlcadaMensal, AlcadaMensal.cliente_id == Cliente.id)
            .where(AlcadaMensal.mes == mes, AlcadaMensal.ano == ano)
            .where(Cliente.representante.isnot(None))
            .order_by(Cliente.representante)
        ).all()]

    return marcas, regionais, reps


# ---------- solicitações ----------

def criar_solicitacao(dados: dict) -> int:
    with _get_session() as session:
        sol = SolicitacaoCupom(
            cliente_id=dados['cliente_id'],
            alcada_id=dados['alcada_id'],
            percentual=dados['percentual'],
            valor_negociado=dados['valor_negociado'],
            status='Enviado',
            solicitado_em=datetime.now(),
        )
        session.add(sol)
        session.commit()
        return sol.id


def get_solicitacoes(filtros: dict = None) -> list[dict]:
    with _get_session() as session:
        stmt = (
            select(
                SolicitacaoCupom.id, SolicitacaoCupom.percentual,
                SolicitacaoCupom.valor_negociado, SolicitacaoCupom.status,
                SolicitacaoCupom.cod_cupom, SolicitacaoCupom.numero_oc,
                SolicitacaoCupom.solicitado_em, SolicitacaoCupom.cupom_recebido_em,
                SolicitacaoCupom.oc_vinculada_em, SolicitacaoCupom.usado_em,
                Cliente.cod_cliente, Cliente.razao_social, Cliente.marca,
                Cliente.representante, Cliente.regional,
                AlcadaMensal.mes, AlcadaMensal.ano,
                AlcadaMensal.media_ponderada, AlcadaMensal.meta_3pct,
                AlcadaMensal.meta_5pct_total, AlcadaMensal.meta_10pct,
            )
            .join(Cliente, Cliente.id == SolicitacaoCupom.cliente_id)
            .join(AlcadaMensal, AlcadaMensal.id == SolicitacaoCupom.alcada_id)
        )

        if filtros:
            if filtros.get('marca'):
                stmt = stmt.where(func.lower(Cliente.marca) == filtros['marca'].lower())
            if filtros.get('status'):
                stmt = stmt.where(SolicitacaoCupom.status == filtros['status'])
            if filtros.get('representante'):
                stmt = stmt.where(Cliente.representante == filtros['representante'])
            if filtros.get('mes'):
                stmt = stmt.where(AlcadaMensal.mes == filtros['mes'])
            if filtros.get('ano'):
                stmt = stmt.where(AlcadaMensal.ano == filtros['ano'])
            if filtros.get('busca'):
                b = f"%{filtros['busca']}%"
                stmt = stmt.where(or_(
                    Cliente.razao_social.ilike(b),
                    Cliente.cod_cliente.ilike(b),
                ))

        stmt = stmt.order_by(SolicitacaoCupom.solicitado_em.desc())
        rows = session.execute(stmt).mappings().all()
        return [dict(r) for r in rows]


def registrar_cupom(solicitacao_id: int, cod_cupom: str):
    with _get_session() as session:
        sol = session.get(SolicitacaoCupom, solicitacao_id)
        if sol:
            sol.status = 'Cupom recebido'
            sol.cod_cupom = cod_cupom
            sol.cupom_recebido_em = datetime.now()
            session.commit()


def vincular_oc(solicitacao_id: int, numero_oc: str):
    with _get_session() as session:
        sol = session.get(SolicitacaoCupom, solicitacao_id)
        if sol:
            sol.status = 'OC vinculada'
            sol.numero_oc = numero_oc
            sol.oc_vinculada_em = datetime.now()
            session.commit()


def marcar_usado(solicitacao_id: int):
    with _get_session() as session:
        sol = session.get(SolicitacaoCupom, solicitacao_id)
        if sol:
            sol.status = 'Usado'
            sol.usado_em = datetime.now()
            session.commit()


def marcar_pendente(solicitacao_id: int):
    with _get_session() as session:
        sol = session.get(SolicitacaoCupom, solicitacao_id)
        if sol:
            sol.status = 'Pendente'
            session.commit()


def get_solicitacoes_para_auto_pendente() -> list[dict]:
    with _get_session() as session:
        rows = session.execute(
            select(SolicitacaoCupom.id)
            .where(
                SolicitacaoCupom.status == 'Enviado',
                SolicitacaoCupom.solicitado_em <= text("datetime('now', '-24 hours')"),
            )
        ).all()
        return [{'id': r[0]} for r in rows]


def ja_tem_solicitacao_ativa(cliente_id: int, alcada_id: int, percentual: int) -> bool:
    with _get_session() as session:
        row = session.execute(
            select(SolicitacaoCupom.id)
            .where(
                SolicitacaoCupom.cliente_id == cliente_id,
                SolicitacaoCupom.alcada_id == alcada_id,
                SolicitacaoCupom.percentual == percentual,
                SolicitacaoCupom.status != 'Usado',
            )
        ).first()
    return row is not None


def get_alcadas_com_solicitacao_ativa() -> set[int]:
    """Retorna set de alcada_ids que possuem ao menos uma solicitação não encerrada."""
    with _get_session() as session:
        rows = session.execute(
            select(SolicitacaoCupom.alcada_id)
            .where(SolicitacaoCupom.status != 'Usado')
            .distinct()
        ).all()
    return {r[0] for r in rows}


# ---------- config_emails ----------

def get_config_emails() -> list[dict]:
    with _get_session() as session:
        rows = session.execute(
            select(ConfigEmail).order_by(ConfigEmail.marca, ConfigEmail.percentual)
        ).scalars().all()
        return [{'id': r.id, 'marca': r.marca, 'percentual': r.percentual,
                 'email_gestor': r.email_gestor} for r in rows]


def salvar_config_email(marca: str, percentual: int, email_gestor: str):
    with _get_session() as session:
        stmt = sqlite_insert(ConfigEmail).values(
            marca=marca, percentual=percentual, email_gestor=email_gestor
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=['marca', 'percentual'],
            set_={'email_gestor': stmt.excluded.email_gestor},
        )
        session.execute(stmt)
        session.commit()


def deletar_config_email(config_id: int):
    with _get_session() as session:
        obj = session.get(ConfigEmail, config_id)
        if obj:
            session.delete(obj)
            session.commit()


def get_email_gestor(marca: str, percentual: int) -> str | None:
    with _get_session() as session:
        row = session.execute(
            select(ConfigEmail.email_gestor).where(
                func.lower(ConfigEmail.marca) == marca.lower(),
                ConfigEmail.percentual == percentual,
            )
        ).scalar_one_or_none()
    return row


# ---------- config_remetente ----------

def get_config_remetente() -> dict | None:
    with _get_session() as session:
        r = session.get(ConfigRemetente, 1)
        return {'nome': r.nome, 'email': r.email, 'app_password': r.app_password} if r else None


def salvar_config_remetente(nome: str, email: str, app_password: str):
    with _get_session() as session:
        stmt = sqlite_insert(ConfigRemetente).values(
            id=1, nome=nome, email=email, app_password=app_password
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=['id'],
            set_={
                'nome': stmt.excluded.nome,
                'email': stmt.excluded.email,
                'app_password': stmt.excluded.app_password,
            },
        )
        session.execute(stmt)
        session.commit()
