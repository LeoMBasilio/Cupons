from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QFrame, QGroupBox, QFormLayout, QMessageBox,
    QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt

from database import db
from ui.estilos import CORES


class TelaConfig(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        # ScrollArea para que o conteúdo não seja cortado em janelas pequenas
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"QScrollArea {{ background:{CORES['bg']}; border:none; }}")
        outer.addWidget(scroll)

        container = QWidget()
        container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        scroll.setWidget(container)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(24)

        titulo = QLabel("Configurações")
        titulo.setObjectName("titulo")
        layout.addWidget(titulo)

        # ---- Conta de envio ----
        grp_conta = QGroupBox("Conta de E-mail (remetente)")
        grp_conta.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        fc = QFormLayout(grp_conta)
        fc.setSpacing(10)

        self.edit_nome_rem = QLineEdit()
        self.edit_nome_rem.setPlaceholderText("Ex: João Silva — aparece no campo De: do e-mail")
        self.edit_nome_rem.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self.edit_email_rem = QLineEdit()
        self.edit_email_rem.setPlaceholderText("seu@gmail.com")
        self.edit_email_rem.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self.edit_app_pass = QLineEdit()
        self.edit_app_pass.setPlaceholderText("Senha de app do Google (16 caracteres)")
        self.edit_app_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.edit_app_pass.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        fc.addRow("Nome exibido:", self.edit_nome_rem)
        fc.addRow("Gmail:", self.edit_email_rem)
        fc.addRow("Senha de app:", self.edit_app_pass)

        btn_salvar_conta = QPushButton("Salvar conta")
        btn_salvar_conta.setMinimumWidth(130)
        btn_salvar_conta.setMaximumWidth(180)
        btn_salvar_conta.clicked.connect(self._salvar_conta)

        lbl_ajuda = QLabel(
            '<a href="https://myaccount.google.com/apppasswords" style="color:#3498db;">'
            'Como criar uma senha de app Google</a>'
        )
        lbl_ajuda.setOpenExternalLinks(True)
        lbl_ajuda.setStyleSheet("border:none;font-size:11px;")

        fc.addRow("", btn_salvar_conta)
        fc.addRow("", lbl_ajuda)

        layout.addWidget(grp_conta)

        # ---- E-mails dos gestores ----
        grp_gestores = QGroupBox("E-mails dos Gestores (por Marca + Percentual)")
        grp_gestores.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        gl = QVBoxLayout(grp_gestores)
        gl.setSpacing(10)

        add_frame = QFrame()
        add_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        add_frame.setStyleSheet(f"""
            QFrame {{ background:{CORES['bg_card']}; border-radius:6px;
                      border:1px solid {CORES['borda']}; padding:4px; }}
        """)
        add_l = QHBoxLayout(add_frame)
        add_l.setSpacing(10)

        add_l.addWidget(QLabel("Marca:"))
        self.combo_marca_add = QComboBox()
        self.combo_marca_add.addItems(["SBD", "Irwin"])
        self.combo_marca_add.setMinimumWidth(80)
        add_l.addWidget(self.combo_marca_add)

        add_l.addWidget(QLabel("Cupom:"))
        self.combo_pct_add = QComboBox()
        self.combo_pct_add.addItems(["3%", "5%", "10%"])
        self.combo_pct_add.setMinimumWidth(65)
        add_l.addWidget(self.combo_pct_add)

        add_l.addWidget(QLabel("E-mail do gestor:"))
        self.edit_email_gestor = QLineEdit()
        self.edit_email_gestor.setPlaceholderText("gestor@empresa.com")
        self.edit_email_gestor.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        add_l.addWidget(self.edit_email_gestor)

        btn_add = QPushButton("Adicionar / Atualizar")
        btn_add.setMinimumWidth(155)
        btn_add.setMaximumWidth(200)
        btn_add.clicked.connect(self._adicionar_config)
        add_l.addWidget(btn_add)

        gl.addWidget(add_frame)

        self.tabela_gestores = QTableWidget()
        self.tabela_gestores.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabela_gestores.setColumnCount(4)
        self.tabela_gestores.setHorizontalHeaderLabels(["Marca", "Cupom", "E-mail do gestor", "Ação"])
        hh = self.tabela_gestores.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tabela_gestores.verticalHeader().setVisible(False)
        self.tabela_gestores.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabela_gestores.setMinimumHeight(120)
        gl.addWidget(self.tabela_gestores, stretch=1)

        layout.addWidget(grp_gestores, stretch=1)

        self.atualizar()

    def atualizar(self):
        config = db.get_config_remetente()
        if config:
            self.edit_nome_rem.setText(config.get('nome') or '')
            self.edit_email_rem.setText(config['email'])
            self.edit_app_pass.setText(config['app_password'])
        self._carregar_gestores()

    def _salvar_conta(self):
        nome  = self.edit_nome_rem.text().strip()
        email = self.edit_email_rem.text().strip()
        senha = self.edit_app_pass.text().strip()
        if not email or not senha:
            QMessageBox.warning(self, "Campos obrigatórios", "Preencha o e-mail e a senha de app.")
            return
        db.salvar_config_remetente(nome, email, senha)
        QMessageBox.information(self, "Salvo", "Conta de e-mail salva com sucesso.")

    def _adicionar_config(self):
        marca = self.combo_marca_add.currentText()
        pct = int(self.combo_pct_add.currentText().replace('%', ''))
        email = self.edit_email_gestor.text().strip()
        if not email:
            QMessageBox.warning(self, "Campo obrigatório", "Informe o e-mail do gestor.")
            return
        db.salvar_config_email(marca, pct, email)
        self.edit_email_gestor.clear()
        self._carregar_gestores()

    def _carregar_gestores(self):
        rows = db.get_config_emails()
        self.tabela_gestores.setRowCount(0)
        for ri, r in enumerate(rows):
            self.tabela_gestores.insertRow(ri)
            for ci, val in enumerate([r['marca'], f"{r['percentual']}%", r['email_gestor']]):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                self.tabela_gestores.setItem(ri, ci, item)

            btn_del = QPushButton("Remover")
            btn_del.setStyleSheet(f"""
                QPushButton {{
                    background:{CORES['vermelho']}; color:#fff; border-radius:3px;
                    padding:2px 8px; font-size:11px;
                }}
            """)
            cfg_id = r['id']
            btn_del.clicked.connect(lambda _, i=cfg_id: self._remover(i))
            self.tabela_gestores.setCellWidget(ri, 3, btn_del)

    def _remover(self, cfg_id: int):
        db.deletar_config_email(cfg_id)
        self._carregar_gestores()
