from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor

from database import db
from ui.estilos import CORES

MESES_NOME = ['', 'Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun',
              'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']

CUPONS_POR_NIVEL = {
    '10': ['3%', '5%', '10%'],
    '5':  ['3%', '5%'],
    '3':  ['3%'],
}


def _brl(v):
    try:
        f = float(v)
        if f == 0:
            return '—'
        return f"R$ {f:,.0f}".replace(',', '.')
    except Exception:
        return '—'


def _sep():
    s = QFrame()
    s.setFrameShape(QFrame.Shape.VLine)
    s.setFixedWidth(1)
    s.setStyleSheet(f"background:{CORES['borda']}; border:none;")
    return s


class TelaElegiveis(QWidget):
    solicitar_clicked = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._dados = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)

        titulo = QLabel("Painel de Elegíveis")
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

        fl.addWidget(QLabel("Período"))
        self.combo_mes_ano = QComboBox()
        self.combo_mes_ano.setMinimumWidth(120)
        self.combo_mes_ano.currentIndexChanged.connect(self._on_filtro_changed)
        fl.addWidget(self.combo_mes_ano)

        fl.addSpacing(4)
        fl.addWidget(QLabel("Marca"))
        self.combo_marca = QComboBox()
        self.combo_marca.addItem("Todas")
        self.combo_marca.setMinimumWidth(90)
        self.combo_marca.currentIndexChanged.connect(self._on_filtro_changed)
        fl.addWidget(self.combo_marca)

        fl.addSpacing(4)
        fl.addWidget(QLabel("Cupom"))
        self.combo_pct = QComboBox()
        self.combo_pct.addItems(["Todos", "3%", "5%", "10%"])
        self.combo_pct.setMinimumWidth(80)
        self.combo_pct.currentIndexChanged.connect(self._on_filtro_changed)
        fl.addWidget(self.combo_pct)

        fl.addStretch()
        fl.addWidget(_sep())
        fl.addSpacing(4)

        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar razão social ou código...")
        self.busca.setMinimumWidth(220)
        self.busca.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.busca.textChanged.connect(self._on_filtro_changed)
        fl.addWidget(self.busca)

        btn_limpar = QPushButton("Limpar")
        btn_limpar.setObjectName("btn_secundario")
        btn_limpar.setFixedWidth(80)
        btn_limpar.clicked.connect(self._limpar_filtros)
        fl.addWidget(btn_limpar)

        layout.addWidget(filtros)

        # ── Contagem ──────────────────────────────────────────────────────
        self.lbl_contagem = QLabel("0 clientes elegíveis")
        self.lbl_contagem.setStyleSheet(f"color:{CORES['texto_sub']};font-size:12px;")
        layout.addWidget(self.lbl_contagem)

        # ── Tabela ────────────────────────────────────────────────────────
        self.tabela = QTableWidget()
        self.tabela.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabela.setColumnCount(9)
        self.tabela.setHorizontalHeaderLabels([
            "Cód Cliente", "Razão Social", "Marca",
            "Meta 3%", "Meta 5%", "Ativ. 10%",
            "Cupons disponíveis", "Status", "Ação"
        ])
        hh = self.tabela.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabela.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela.setAlternatingRowColors(True)
        self.tabela.setStyleSheet(
            self.tabela.styleSheet() +
            f"QTableWidget {{ alternate-background-color: {CORES['bg_painel']}; }}"
        )
        layout.addWidget(self.tabela, stretch=1)

    def atualizar(self):
        self._carregar_combos()
        self._carregar_dados()

    def _carregar_combos(self):
        meses = db.get_meses_disponiveis()
        self.combo_mes_ano.blockSignals(True)
        self.combo_mes_ano.clear()
        for r in meses:
            self.combo_mes_ano.addItem(f"{MESES_NOME[r['mes']]}/{r['ano']}", (r['mes'], r['ano']))
        self.combo_mes_ano.blockSignals(False)

        if meses:
            m, a = meses[0]['mes'], meses[0]['ano']
            marcas, _, _ = db.get_filtros_disponiveis(m, a)
            self._preencher_combo(self.combo_marca, marcas, "Todas")

    def _preencher_combo(self, combo: QComboBox, itens: list, placeholder: str):
        combo.blockSignals(True)
        combo.clear()
        combo.addItem(placeholder)
        for item in itens:
            combo.addItem(item)
        combo.blockSignals(False)

    def _get_filtros(self):
        data = self.combo_mes_ano.currentData()
        if not data:
            return None, None, {}
        mes, ano = data
        filtros = {}

        marca = self.combo_marca.currentText()
        if marca not in ("Todas", ""):
            filtros['marca'] = marca

        pct = self.combo_pct.currentText()
        if pct != "Todos":
            filtros['percentual'] = int(pct.replace('%', ''))

        busca = self.busca.text().strip()
        if busca:
            filtros['busca'] = busca

        return mes, ano, filtros

    def _on_filtro_changed(self):
        self._carregar_dados()

    def _limpar_filtros(self):
        self.combo_marca.setCurrentIndex(0)
        self.combo_pct.setCurrentIndex(0)
        self.busca.clear()

    def _carregar_dados(self):
        mes, ano, filtros = self._get_filtros()
        if mes is None:
            self._renderizar([])
            return
        rows = db.get_elegiveis(mes, ano, filtros)
        self._renderizar([dict(r) for r in rows])

    def _renderizar(self, dados: list):
        self.tabela.setRowCount(0)
        self.lbl_contagem.setText(f"{len(dados)} cliente(s) elegível(is)")

        for row_idx, d in enumerate(dados):
            self.tabela.insertRow(row_idx)
            nivel = d.get('nivel_elegivel', '3')
            cupons = ' · '.join(CUPONS_POR_NIVEL.get(str(nivel), ['3%']))

            tem_sol = any(
                db.ja_tem_solicitacao_ativa(d['cliente_id'], d['alcada_id'], p)
                for p in [3, 5, 10]
            )
            status_txt = "Solicitação ativa" if tem_sol else "Sem solicitação"
            status_cor = CORES['verde'] if tem_sol else CORES['texto_sub']

            cols = [
                d.get('cod_cliente', ''),
                d.get('razao_social', ''),
                d.get('marca', ''),
                _brl(d.get('meta_3pct', 0)),
                _brl(d.get('meta_5pct_total', 0)),
                _brl(d.get('meta_10pct', 0)),
                cupons,
                status_txt,
            ]

            for col_idx, val in enumerate(cols):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                if col_idx == 7:
                    item.setForeground(QColor(status_cor))
                self.tabela.setItem(row_idx, col_idx, item)

            btn = QPushButton("Solicitar")
            btn.setStyleSheet(f"""
                QPushButton {{
                    background:{CORES['acento']}; color:#fff; border-radius:4px;
                    padding:4px 12px; font-size:12px; font-weight:bold;
                }}
                QPushButton:hover {{ background:#c73652; }}
            """)
            btn.clicked.connect(lambda _, dado=d: self.solicitar_clicked.emit(dado))
            self.tabela.setCellWidget(row_idx, 8, btn)

        self.tabela.resizeRowsToContents()
