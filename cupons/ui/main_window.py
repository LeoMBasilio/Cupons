from PyQt6.QtWidgets import QMainWindow, QTabWidget, QStatusBar, QLabel
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from ui.tela_importacao import TelaImportacao
from ui.tela_elegiveis import TelaElegiveis
from ui.tela_formulario import DialogFormulario
from ui.tela_historico import TelaHistorico
from ui.tela_config import TelaConfig
from ui.estilos import CORES


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dashboard de Cupons SBD")
        self.setMinimumSize(900, 600)
        self._build_ui()

    def _build_ui(self):
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.setCentralWidget(self.tabs)

        self.tela_import  = TelaImportacao()
        self.tela_elegiveis = TelaElegiveis()
        self.tela_historico = TelaHistorico()
        self.tela_config  = TelaConfig()

        self.tabs.addTab(self.tela_import,    "📥  Importar Planilha")
        self.tabs.addTab(self.tela_elegiveis, "✅  Elegíveis")
        self.tabs.addTab(self.tela_historico, "📋  Histórico")
        self.tabs.addTab(self.tela_config,    "⚙️  Configurações")

        # Conecta sinais
        self.tela_import.importacao_concluida.connect(self._on_importacao_concluida)
        self.tela_elegiveis.solicitar_clicked.connect(self._abrir_formulario)
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.setStyleSheet(f"background:{CORES['bg_painel']};color:{CORES['texto_sub']};")
        self.status.showMessage("Pronto")

    def _on_importacao_concluida(self):
        self.tela_elegiveis.atualizar()
        self.tela_historico.atualizar()
        self.status.showMessage("Planilha importada — painel atualizado.")

    def _abrir_formulario(self, dados_cliente: dict):
        dialog = DialogFormulario(dados_cliente, self)
        dialog.solicitacao_enviada.connect(self._on_solicitacao_enviada)
        dialog.exec()

    def _on_solicitacao_enviada(self):
        self.tela_elegiveis.atualizar()
        self.tela_historico.atualizar()
        self.status.showMessage("Solicitação registrada com sucesso.")

    def _on_tab_changed(self, idx: int):
        if idx == 1:
            self.tela_elegiveis.atualizar()
        elif idx == 2:
            self.tela_historico.atualizar()
        elif idx == 3:
            self.tela_config.atualizar()
