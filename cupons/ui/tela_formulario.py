from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QDoubleSpinBox, QFrame, QTextBrowser, QMessageBox,
    QGridLayout, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal

from database import db
from services import email_service
from ui.estilos import CORES

CUPONS_POR_NIVEL = {
    '10': [3, 5, 10],
    '5':  [3, 5],
    '3':  [3],
}


def _brl(v):
    try:
        return f"R$ {float(v):,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    except Exception:
        return '—'


class DialogFormulario(QDialog):
    solicitacao_enviada = pyqtSignal()

    def __init__(self, dados_cliente: dict, parent=None):
        super().__init__(parent)
        self._dados = dados_cliente
        self.setWindowTitle("Solicitar Cupom")
        self.setMinimumWidth(760)
        self.setMinimumHeight(560)
        self.setSizeGripEnabled(True)
        self.setStyleSheet(f"background:{CORES['bg']};color:{CORES['texto']};")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        titulo = QLabel("Solicitação de Cupom")
        titulo.setObjectName("titulo")
        layout.addWidget(titulo)

        # Dados do cliente
        grupo_cliente = QFrame()
        grupo_cliente.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        grupo_cliente.setStyleSheet(f"""
            QFrame {{ background:{CORES['bg_painel']}; border-radius:8px;
                      border:1px solid {CORES['borda']}; padding:4px; }}
        """)
        gc_layout = QGridLayout(grupo_cliente)
        gc_layout.setSpacing(8)
        for col in range(4):
            gc_layout.setColumnStretch(col, 1)

        campos = [
            ("Razão Social:", self._dados.get('razao_social', '')),
            ("Cód. Cliente:", self._dados.get('cod_cliente', '')),
            ("Marca:", self._dados.get('marca', '')),
            ("Representante:", self._dados.get('representante', '')),
            ("Regional:", self._dados.get('regional', '')),
            ("Canal:", self._dados.get('canal', '')),
            ("Subcanal:", self._dados.get('subcanal', '')),
            ("Lista de Preço:", self._dados.get('lista_preco_sap', '')),
        ]

        for i, (label, valor) in enumerate(campos):
            row, col = divmod(i, 2)
            lbl = QLabel(label)
            lbl.setStyleSheet(f"color:{CORES['texto_sub']};font-size:11px;border:none;")
            val = QLabel(str(valor))
            val.setStyleSheet(f"color:{CORES['texto']};font-weight:bold;border:none;")
            val.setWordWrap(True)
            gc_layout.addWidget(lbl, row, col * 2)
            gc_layout.addWidget(val, row, col * 2 + 1)

        layout.addWidget(grupo_cliente)

        # Seleção cupom + valor
        sel_frame = QFrame()
        sel_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sel_frame.setStyleSheet(f"""
            QFrame {{ background:{CORES['bg_painel']}; border-radius:8px;
                      border:1px solid {CORES['borda']}; padding:4px; }}
        """)
        sel_layout = QHBoxLayout(sel_frame)
        sel_layout.setSpacing(16)

        nivel = str(self._dados.get('nivel_elegivel', '3'))
        pcts_disponiveis = CUPONS_POR_NIVEL.get(nivel, [3])

        lbl_pct = QLabel("Percentual do cupom:")
        lbl_pct.setStyleSheet("border:none;")
        lbl_pct.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.combo_pct = QComboBox()
        self.combo_pct.setMinimumWidth(90)
        for p in pcts_disponiveis:
            self.combo_pct.addItem(f"{p}%", p)
        self.combo_pct.currentIndexChanged.connect(self._atualizar_preview)

        lbl_valor = QLabel("Valor Negociado R$:")
        lbl_valor.setStyleSheet("border:none;")
        lbl_valor.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.spin_valor = QDoubleSpinBox()
        self.spin_valor.setRange(0, 99_999_999)
        self.spin_valor.setDecimals(2)
        self.spin_valor.setSingleStep(100)
        self.spin_valor.setMinimumWidth(160)
        self.spin_valor.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.spin_valor.setPrefix("R$ ")
        self.spin_valor.valueChanged.connect(self._atualizar_preview)

        sel_layout.addWidget(lbl_pct)
        sel_layout.addWidget(self.combo_pct)
        sel_layout.addSpacing(20)
        sel_layout.addWidget(lbl_valor)
        sel_layout.addWidget(self.spin_valor)
        sel_layout.addStretch()
        layout.addWidget(sel_frame)

        # Preview
        lbl_prev = QLabel("Preview do e-mail")
        lbl_prev.setStyleSheet(f"color:{CORES['texto_sub']};font-size:12px;font-weight:bold;")
        layout.addWidget(lbl_prev)

        self.preview = QTextBrowser()
        self.preview.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.preview.setMinimumHeight(160)
        self.preview.setStyleSheet(f"""
            QTextBrowser {{
                background:{CORES['bg_card']};
                border:1px solid {CORES['borda']};
                border-radius:6px;
                color:{CORES['texto']};
                font-size:12px;
                padding:8px;
            }}
        """)
        layout.addWidget(self.preview, stretch=1)

        # Alertas
        self.lbl_alerta_min = QLabel("")
        self.lbl_alerta_min.setStyleSheet(f"color:{CORES['azul']};font-size:12px;")
        self.lbl_alerta_min.setVisible(False)
        self.lbl_alerta_min.setWordWrap(True)
        layout.addWidget(self.lbl_alerta_min)

        self.lbl_alerta = QLabel("")
        self.lbl_alerta.setStyleSheet(f"color:{CORES['amarelo']};font-size:12px;")
        self.lbl_alerta.setVisible(False)
        self.lbl_alerta.setWordWrap(True)
        layout.addWidget(self.lbl_alerta)

        # Botões
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.setObjectName("btn_secundario")
        btn_cancelar.setMinimumWidth(110)
        btn_cancelar.clicked.connect(self.reject)

        self.btn_enviar = QPushButton("Enviar solicitação")
        self.btn_enviar.setMinimumWidth(160)
        self.btn_enviar.clicked.connect(self._enviar)

        btn_layout.addWidget(btn_cancelar)
        btn_layout.addWidget(self.btn_enviar)
        layout.addLayout(btn_layout)

        self._atualizar_preview()

    def _atualizar_preview(self):
        pct = self.combo_pct.currentData() or 3
        valor = self.spin_valor.value()
        self.preview.setHtml(email_service.montar_preview(self._dados, pct, valor))

        if pct == 10:
            meta_10 = self._dados.get('meta_10pct', 0) or 0
            if meta_10 > 0 and valor < meta_10:
                self.lbl_alerta_min.setText(
                    f"ℹ  Cupom 10% exige valor mínimo de {_brl(meta_10)}. "
                    f"Valor informado: {_brl(valor)}."
                )
                self.lbl_alerta_min.setVisible(True)
            else:
                self.lbl_alerta_min.setVisible(False)
        else:
            self.lbl_alerta_min.setVisible(False)

        tem_ativa = db.ja_tem_solicitacao_ativa(
            self._dados['cliente_id'], self._dados['alcada_id'], pct
        )
        if tem_ativa:
            self.lbl_alerta.setText(
                f"⚠  Este cliente já possui uma solicitação ativa de {pct}% neste mês."
            )
            self.lbl_alerta.setVisible(True)
        else:
            self.lbl_alerta.setVisible(False)

    def _enviar(self):
        pct = self.combo_pct.currentData()
        valor = self.spin_valor.value()

        if valor <= 0:
            QMessageBox.warning(self, "Valor inválido", "Informe o valor negociado.")
            return

        if pct == 10:
            meta_10 = self._dados.get('meta_10pct', 0) or 0
            if meta_10 > 0 and valor < meta_10:
                QMessageBox.warning(
                    self, "Valor abaixo do mínimo",
                    f"O cupom de 10% exige valor mínimo de {_brl(meta_10)}.\n"
                    f"Valor informado: {_brl(valor)}."
                )
                return

        tem_ativa = db.ja_tem_solicitacao_ativa(
            self._dados['cliente_id'], self._dados['alcada_id'], pct
        )
        if tem_ativa:
            resp = QMessageBox.question(
                self, "Solicitação duplicada",
                f"Já existe uma solicitação ativa de {pct}% para este cliente.\n"
                f"Deseja continuar mesmo assim?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if resp != QMessageBox.StandardButton.Yes:
                return

        resultado = email_service.enviar_email(self._dados, pct, valor)
        if resultado == 'ok':
            db.criar_solicitacao({
                'cliente_id':     self._dados['cliente_id'],
                'alcada_id':      self._dados['alcada_id'],
                'percentual':     pct,
                'valor_negociado': valor,
            })
            QMessageBox.information(self, "Sucesso", "Solicitação enviada com sucesso!")
            self.solicitacao_enviada.emit()
            self.accept()
        else:
            QMessageBox.critical(self, "Erro ao enviar", resultado)
