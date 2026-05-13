from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame, QSizePolicy,
    QInputDialog, QMessageBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QFont

from database import db
from ui.estilos import CORES, STATUS_COR

MESES_NOME = ['', 'Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun',
              'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']

STATUS_LISTA = ['Todos', 'Enviado', 'Pendente', 'Cupom recebido', 'OC vinculada', 'Usado']

_ROW_HEIGHT = 36


def _fmt_dt(v):
    if not v:
        return '—'
    return str(v)[:16].replace('T', ' ')


def _brl(v):
    try:
        return f"R$ {float(v):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    except Exception:
        return '—'


def _sep():
    s = QFrame()
    s.setFrameShape(QFrame.Shape.VLine)
    s.setFixedWidth(1)
    s.setStyleSheet(f"background:{CORES['borda']}; border:none;")
    return s


class _Worker(QThread):
    concluido = pyqtSignal(list)

    def __init__(self, filtros):
        super().__init__()
        self.filtros = filtros

    def run(self):
        rows = db.get_solicitacoes(self.filtros)
        self.concluido.emit([dict(r) for r in rows])


class TelaHistorico(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        titulo = QLabel("Histórico de Solicitações")
        titulo.setObjectName("titulo")
        layout.addWidget(titulo)

        # ── Barra de filtros ──────────────────────────────────────────────
        filtros = QFrame()
        filtros.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        filtros.setStyleSheet(f"""
            QFrame {{
                background: {CORES['bg_painel']};
                border: 1px solid {CORES['borda']};
                border-radius: 8px;
            }}
            QLabel {{
                color: {CORES['texto_sub']};
                font-size: 11px;
                font-weight: bold;
                border: none;
                background: transparent;
            }}
        """)
        fl = QHBoxLayout(filtros)
        fl.setContentsMargins(14, 10, 14, 10)
        fl.setSpacing(8)

        fl.addWidget(QLabel("Status"))
        self.combo_status = QComboBox()
        self.combo_status.addItems(STATUS_LISTA)
        self.combo_status.setMinimumWidth(140)
        self.combo_status.currentIndexChanged.connect(self._carregar)
        fl.addWidget(self.combo_status)

        fl.addSpacing(4)
        fl.addWidget(QLabel("Marca"))
        self.combo_marca = QComboBox()
        self.combo_marca.addItem("Todas")
        self.combo_marca.setMinimumWidth(90)
        self.combo_marca.currentIndexChanged.connect(self._carregar)
        fl.addWidget(self.combo_marca)

        fl.addSpacing(4)
        fl.addWidget(QLabel("Período"))
        self.combo_mes_ano = QComboBox()
        self.combo_mes_ano.addItem("Todos", None)
        self.combo_mes_ano.setMinimumWidth(110)
        self.combo_mes_ano.currentIndexChanged.connect(self._carregar)
        fl.addWidget(self.combo_mes_ano)

        fl.addStretch()
        fl.addWidget(_sep())
        fl.addSpacing(4)

        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar cliente ou código...")
        self.busca.setMinimumWidth(220)
        self.busca.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.busca.textChanged.connect(self._carregar)
        fl.addWidget(self.busca)

        btn_limpar = QPushButton("Limpar")
        btn_limpar.setObjectName("btn_secundario")
        btn_limpar.setFixedWidth(80)
        btn_limpar.clicked.connect(self._limpar_filtros)
        fl.addWidget(btn_limpar)

        layout.addWidget(filtros)

        # ── Contagem ──────────────────────────────────────────────────────
        self.lbl_contagem = QLabel("—")
        self.lbl_contagem.setStyleSheet(f"color:{CORES['texto_sub']};font-size:12px;")
        layout.addWidget(self.lbl_contagem)

        # ── Tabela ────────────────────────────────────────────────────────
        self.tabela = QTableWidget()
        self.tabela.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabela.setColumnCount(11)
        self.tabela.setHorizontalHeaderLabels([
            "ID", "Cliente", "Marca", "%", "Valor Negociado",
            "Status", "Cód. Cupom", "Nº OC", "Solicitado em", "Cupom em", "Ações"
        ])
        hh = self.tabela.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        vh = self.tabela.verticalHeader()
        vh.setVisible(False)
        vh.setDefaultSectionSize(_ROW_HEIGHT)
        vh.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setStyleSheet(
            self.tabela.styleSheet() +
            f"QTableWidget {{ alternate-background-color: {CORES['bg_painel']}; }}"
        )
        layout.addWidget(self.tabela, stretch=1)

    def atualizar(self):
        self._carregar_combos()
        self._carregar()

    def _carregar_combos(self):
        meses = db.get_meses_disponiveis()
        marcas, _, _ = db.get_filtros_disponiveis(0, 0)

        self.combo_marca.blockSignals(True)
        self.combo_marca.clear()
        self.combo_marca.addItem("Todas")
        for m in marcas:
            self.combo_marca.addItem(m)
        self.combo_marca.blockSignals(False)

        self.combo_mes_ano.blockSignals(True)
        self.combo_mes_ano.clear()
        self.combo_mes_ano.addItem("Todos", None)
        for r in meses:
            self.combo_mes_ano.addItem(f"{MESES_NOME[r['mes']]}/{r['ano']}", (r['mes'], r['ano']))
        self.combo_mes_ano.blockSignals(False)

    def _get_filtros(self):
        filtros = {}
        status = self.combo_status.currentText()
        if status != "Todos":
            filtros['status'] = status

        marca = self.combo_marca.currentText()
        if marca != "Todas":
            filtros['marca'] = marca

        data = self.combo_mes_ano.currentData()
        if data:
            filtros['mes'], filtros['ano'] = data

        busca = self.busca.text().strip()
        if busca:
            filtros['busca'] = busca

        return filtros

    def _limpar_filtros(self):
        self.combo_status.setCurrentIndex(0)
        self.combo_marca.setCurrentIndex(0)
        self.combo_mes_ano.setCurrentIndex(0)
        self.busca.clear()

    def _carregar(self):
        self.lbl_contagem.setText("Carregando…")
        self.tabela.setEnabled(False)

        if self._worker and self._worker.isRunning():
            self._worker.concluido.disconnect()
            self._worker.quit()
            self._worker.wait()

        self._worker = _Worker(self._get_filtros())
        self._worker.concluido.connect(self._renderizar)
        self._worker.start()

    def _renderizar(self, dados: list):
        self.tabela.setUpdatesEnabled(False)
        self.tabela.setRowCount(0)

        for ri, d in enumerate(dados):
            self.tabela.insertRow(ri)
            status = d.get('status', '')
            cor_status = STATUS_COR.get(status, CORES['texto'])

            cols = [
                str(d.get('id', '')),
                f"{d.get('razao_social', '')}  ({d.get('cod_cliente', '')})",
                d.get('marca', ''),
                f"{d.get('percentual', '')}%",
                _brl(d.get('valor_negociado', 0)),
                status,
                d.get('cod_cupom') or '—',
                d.get('numero_oc') or '—',
                _fmt_dt(d.get('solicitado_em')),
                _fmt_dt(d.get('cupom_recebido_em')),
            ]

            for ci, val in enumerate(cols):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                if ci == 5:
                    item.setForeground(QColor(cor_status))
                    item.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
                self.tabela.setItem(ri, ci, item)

            btn_frame = QFrame()
            btn_frame.setStyleSheet("background:transparent;")
            btn_l = QHBoxLayout(btn_frame)
            btn_l.setContentsMargins(4, 2, 4, 2)
            btn_l.setSpacing(4)
            self._adicionar_acoes(btn_l, d)
            self.tabela.setCellWidget(ri, 10, btn_frame)

        self.tabela.setUpdatesEnabled(True)
        self.tabela.setEnabled(True)
        self.lbl_contagem.setText(f"{len(dados)} solicitação(ões)")

    def _adicionar_acoes(self, layout: QHBoxLayout, d: dict):
        status = d.get('status', '')
        sid = d['id']

        def btn(texto, cor, slot):
            b = QPushButton(texto)
            b.setStyleSheet(f"""
                QPushButton {{
                    background:{cor}; color:#fff; border-radius:3px;
                    padding:2px 8px; font-size:11px; font-weight:bold;
                }}
            """)
            b.clicked.connect(slot)
            layout.addWidget(b)

        if status == 'Enviado':
            btn("Pendente", CORES['amarelo'], lambda _, i=sid: self._acao_pendente(i))
            btn("Registrar cupom", CORES['verde'], lambda _, i=sid: self._acao_cupom(i))
        elif status == 'Pendente':
            btn("Registrar cupom", CORES['verde'], lambda _, i=sid: self._acao_cupom(i))
        elif status == 'Cupom recebido':
            btn("Vincular OC", CORES['azul'], lambda _, i=sid: self._acao_oc(i))
        elif status == 'OC vinculada':
            btn("Marcar Usado", CORES['cinza'], lambda _, i=sid: self._acao_usado(i))

        if not layout.count():
            layout.addWidget(QLabel("—"))

    def _acao_pendente(self, sid):
        db.marcar_pendente(sid)
        self._carregar()

    def _acao_cupom(self, sid):
        texto, ok = QInputDialog.getText(self, "Registrar cupom", "Código do cupom:")
        if ok and texto.strip():
            db.registrar_cupom(sid, texto.strip())
            self._carregar()

    def _acao_oc(self, sid):
        texto, ok = QInputDialog.getText(self, "Vincular OC", "Número da OC:")
        if ok and texto.strip():
            db.vincular_oc(sid, texto.strip())
            self._carregar()

    def _acao_usado(self, sid):
        resp = QMessageBox.question(
            self, "Marcar como Usado",
            "Confirma que o cupom foi utilizado e o ciclo está encerrado?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if resp == QMessageBox.StandardButton.Yes:
            db.marcar_usado(sid)
            self._carregar()
