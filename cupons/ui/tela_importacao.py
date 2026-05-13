from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QProgressBar, QFrame, QGridLayout, QSizePolicy
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

from services.importacao import importar_planilha
from ui.estilos import CORES

MESES_NOME = ['', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
              'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']


class WorkerImportacao(QThread):
    concluido = pyqtSignal(dict)
    erro = pyqtSignal(str)

    def __init__(self, caminho):
        super().__init__()
        self.caminho = caminho

    def run(self):
        try:
            self.concluido.emit(importar_planilha(self.caminho))
        except Exception as e:
            self.erro.emit(str(e))


class CardMetrica(QFrame):
    def __init__(self, titulo: str, valor: str, cor: str = CORES['acento']):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setMinimumHeight(90)
        self.setStyleSheet(f"""
            QFrame {{
                background: {CORES['bg_card']};
                border: 1px solid {CORES['borda']};
                border-radius: 10px;
            }}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        lbl_titulo = QLabel(titulo)
        lbl_titulo.setStyleSheet(f"color:{CORES['texto_sub']};font-size:11px;border:none;")
        lbl_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_titulo.setWordWrap(True)

        self.lbl_valor = QLabel(valor)
        self.lbl_valor.setStyleSheet(f"color:{cor};font-size:24px;font-weight:bold;border:none;")
        self.lbl_valor.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(lbl_titulo)
        layout.addWidget(self.lbl_valor)

    def set_valor(self, v: str):
        self.lbl_valor.setText(v)


class TelaImportacao(QWidget):
    importacao_concluida = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._arquivo = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 25)
        layout.setSpacing(20)

        titulo = QLabel("Importação da Planilha")
        titulo.setObjectName("titulo")
        sub = QLabel("Faça upload da planilha mensal .xlsx para atualizar as alçadas e identificar os clientes elegíveis.")
        sub.setObjectName("subtitulo")
        sub.setWordWrap(True)
        layout.addWidget(titulo)
        layout.addWidget(sub)

        # Área de upload — expande para preencher o espaço disponível
        self.frame_upload = QFrame()
        self.frame_upload.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.frame_upload.setStyleSheet(f"""
            QFrame {{
                background: {CORES['bg_painel']};
                border: 2px dashed {CORES['borda']};
                border-radius: 12px;
                padding: 20px;
            }}
        """)
        upload_layout = QVBoxLayout(self.frame_upload)
        upload_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        upload_layout.setSpacing(14)

        icone = QLabel("📂")
        icone.setFont(QFont("Segoe UI Emoji", 36))
        icone.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icone.setStyleSheet("border:none;")

        self.lbl_arquivo = QLabel("Nenhum arquivo selecionado")
        self.lbl_arquivo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_arquivo.setStyleSheet(f"color:{CORES['texto_sub']};border:none;")

        self.btn_selecionar = QPushButton("Selecionar arquivo .xlsx")
        self.btn_selecionar.setMinimumWidth(200)
        self.btn_selecionar.setMaximumWidth(300)
        self.btn_selecionar.clicked.connect(self._selecionar_arquivo)

        self.btn_importar = QPushButton("Importar planilha")
        self.btn_importar.setObjectName("btn_verde")
        self.btn_importar.setMinimumWidth(200)
        self.btn_importar.setMaximumWidth(300)
        self.btn_importar.setEnabled(False)
        self.btn_importar.clicked.connect(self._importar)

        upload_layout.addWidget(icone)
        upload_layout.addWidget(self.lbl_arquivo)
        upload_layout.addWidget(self.btn_selecionar, alignment=Qt.AlignmentFlag.AlignCenter)
        upload_layout.addWidget(self.btn_importar, alignment=Qt.AlignmentFlag.AlignCenter)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(6)
        self.progress.setStyleSheet(f"""
            QProgressBar {{ border:none; border-radius:3px; background:{CORES['borda']}; }}
            QProgressBar::chunk {{ background:{CORES['acento']}; border-radius:3px; }}
        """)
        upload_layout.addWidget(self.progress)

        layout.addWidget(self.frame_upload, stretch=1)

        # Cards de resultado
        self.frame_resultado = QFrame()
        self.frame_resultado.setVisible(False)
        self.frame_resultado.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        res_layout = QVBoxLayout(self.frame_resultado)
        res_layout.setSpacing(12)

        lbl_res = QLabel("Resultado da importação")
        lbl_res.setStyleSheet(f"color:{CORES['texto']};font-weight:bold;font-size:14px;")
        res_layout.addWidget(lbl_res)

        grid = QGridLayout()
        grid.setSpacing(12)
        for col in range(3):
            grid.setColumnStretch(col, 1)

        self.card_total   = CardMetrica("Linhas processadas", "—", CORES['azul'])
        self.card_novos   = CardMetrica("Clientes novos", "—", CORES['verde'])
        self.card_atualiz = CardMetrica("Clientes atualizados", "—", CORES['texto'])
        self.card_el3     = CardMetrica("Elegíveis 3%", "—", '#e67e22')
        self.card_el5     = CardMetrica("Elegíveis 5%", "—", CORES['amarelo'])
        self.card_el10    = CardMetrica("Elegíveis 10%", "—", CORES['acento'])

        grid.addWidget(self.card_total,   0, 0)
        grid.addWidget(self.card_novos,   0, 1)
        grid.addWidget(self.card_atualiz, 0, 2)
        grid.addWidget(self.card_el3,     1, 0)
        grid.addWidget(self.card_el5,     1, 1)
        grid.addWidget(self.card_el10,    1, 2)
        res_layout.addLayout(grid)

        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setWordWrap(True)
        res_layout.addWidget(self.lbl_status)

        layout.addWidget(self.frame_resultado)

    def _selecionar_arquivo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Selecionar planilha", "", "Excel (*.xlsx *.xls)")
        if path:
            self._arquivo = path
            nome = path.replace('\\', '/').split('/')[-1]
            self.lbl_arquivo.setText(nome)
            self.lbl_arquivo.setStyleSheet(f"color:{CORES['texto']};border:none;")
            self.btn_importar.setEnabled(True)

    def _importar(self):
        if not self._arquivo:
            return
        self.btn_selecionar.setEnabled(False)
        self.btn_importar.setEnabled(False)
        self.progress.setVisible(True)
        self.frame_resultado.setVisible(False)

        self._worker = WorkerImportacao(self._arquivo)
        self._worker.concluido.connect(self._on_concluido)
        self._worker.erro.connect(self._on_erro)
        self._worker.start()

    def _on_concluido(self, r: dict):
        self.progress.setVisible(False)
        self.btn_selecionar.setEnabled(True)
        self.btn_importar.setEnabled(True)

        self.card_total.set_valor(str(r['total_linhas']))
        self.card_novos.set_valor(str(r['novos_clientes']))
        self.card_atualiz.set_valor(str(r['atualizados']))
        self.card_el3.set_valor(str(r['elegiveis_3']))
        self.card_el5.set_valor(str(r['elegiveis_5']))
        self.card_el10.set_valor(str(r['elegiveis_10']))

        mes_nome = MESES_NOME[r['mes']] if r['mes'] else str(r['mes'])
        self.lbl_status.setText(f"✅  Planilha de {mes_nome}/{r['ano']} importada com sucesso.")
        self.lbl_status.setStyleSheet(f"color:{CORES['verde']};font-weight:bold;")
        self.frame_resultado.setVisible(True)
        self.importacao_concluida.emit()

    def _on_erro(self, msg: str):
        self.progress.setVisible(False)
        self.btn_selecionar.setEnabled(True)
        self.btn_importar.setEnabled(True)
        self.lbl_status.setText(f"❌  Erro: {msg}")
        self.lbl_status.setStyleSheet(f"color:{CORES['vermelho']};")
        self.frame_resultado.setVisible(True)
