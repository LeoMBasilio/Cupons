from datetime import date, datetime
from sqlalchemy import (
    Integer, String, Float, Date, DateTime, ForeignKey,
    UniqueConstraint, CheckConstraint, event
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Cliente(Base):
    __tablename__ = 'clientes'
    __table_args__ = (UniqueConstraint('cod_cliente', 'marca'),)

    id:              Mapped[int]  = mapped_column(Integer, primary_key=True)
    cod_cliente:     Mapped[str]  = mapped_column(String, nullable=False)
    razao_social:    Mapped[str]  = mapped_column(String, nullable=False)
    lista_preco_sap: Mapped[str | None] = mapped_column(String)
    canal:           Mapped[str | None] = mapped_column(String)
    subcanal:        Mapped[str | None] = mapped_column(String)
    representante:   Mapped[str | None] = mapped_column(String)
    cod_rep_sap:     Mapped[str | None] = mapped_column(String)
    regional:        Mapped[str | None] = mapped_column(String)
    nacional:        Mapped[str | None] = mapped_column(String)
    marca:           Mapped[str | None] = mapped_column(String)
    criado_em:       Mapped[date]       = mapped_column(Date, default=date.today)

    alcadas:      Mapped[list['AlcadaMensal']]    = relationship(back_populates='cliente')
    solicitacoes: Mapped[list['SolicitacaoCupom']] = relationship(back_populates='cliente')


class AlcadaMensal(Base):
    __tablename__ = 'alcadas_mensais'
    __table_args__ = (UniqueConstraint('cliente_id', 'mes', 'ano'),)

    id:               Mapped[int]   = mapped_column(Integer, primary_key=True)
    cliente_id:       Mapped[int]   = mapped_column(ForeignKey('clientes.id'), nullable=False)
    mes:              Mapped[int]   = mapped_column(Integer, nullable=False)
    ano:              Mapped[int]   = mapped_column(Integer, nullable=False)
    media_ponderada:  Mapped[float] = mapped_column(Float, default=0.0)
    meta_3pct:        Mapped[float] = mapped_column(Float, default=0.0)
    meta_5pct_outros: Mapped[float] = mapped_column(Float, default=0.0)
    meta_5pct_stanley:Mapped[float] = mapped_column(Float, default=0.0)
    meta_5pct_total:  Mapped[float] = mapped_column(Float, default=0.0)
    meta_10pct:       Mapped[float] = mapped_column(Float, default=0.0)
    atualizado_em:    Mapped[date]  = mapped_column(Date, default=date.today)

    cliente:      Mapped['Cliente']             = relationship(back_populates='alcadas')
    solicitacoes: Mapped[list['SolicitacaoCupom']] = relationship(back_populates='alcada')


class SolicitacaoCupom(Base):
    __tablename__ = 'solicitacoes_cupom'
    __table_args__ = (CheckConstraint('percentual IN (3, 5, 10)', name='ck_percentual'),)

    id:                Mapped[int]        = mapped_column(Integer, primary_key=True)
    cliente_id:        Mapped[int]        = mapped_column(ForeignKey('clientes.id'), nullable=False)
    alcada_id:         Mapped[int]        = mapped_column(ForeignKey('alcadas_mensais.id'), nullable=False)
    percentual:        Mapped[int]        = mapped_column(Integer, nullable=False)
    valor_negociado:   Mapped[float | None] = mapped_column(Float)
    status:            Mapped[str]        = mapped_column(String, nullable=False, default='Enviado')
    cod_cupom:         Mapped[str | None] = mapped_column(String)
    numero_oc:         Mapped[str | None] = mapped_column(String)
    solicitado_em:     Mapped[datetime]   = mapped_column(DateTime, default=datetime.now)
    cupom_recebido_em: Mapped[datetime | None] = mapped_column(DateTime)
    oc_vinculada_em:   Mapped[datetime | None] = mapped_column(DateTime)
    usado_em:          Mapped[datetime | None] = mapped_column(DateTime)

    cliente: Mapped['Cliente']      = relationship(back_populates='solicitacoes')
    alcada:  Mapped['AlcadaMensal'] = relationship(back_populates='solicitacoes')


class ConfigEmail(Base):
    __tablename__ = 'config_emails'
    __table_args__ = (
        UniqueConstraint('marca', 'percentual'),
        CheckConstraint('percentual IN (3, 5, 10)', name='ck_pct_email'),
    )

    id:           Mapped[int] = mapped_column(Integer, primary_key=True)
    marca:        Mapped[str] = mapped_column(String, nullable=False)
    percentual:   Mapped[int] = mapped_column(Integer, nullable=False)
    email_gestor: Mapped[str] = mapped_column(String, nullable=False)


class ConfigRemetente(Base):
    __tablename__ = 'config_remetente'

    id:           Mapped[int]      = mapped_column(Integer, primary_key=True, default=1)
    nome:         Mapped[str|None] = mapped_column(String)
    email:        Mapped[str]      = mapped_column(String, nullable=False)
    app_password: Mapped[str]      = mapped_column(String, nullable=False)
