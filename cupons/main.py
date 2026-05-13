import sys
import os

# Garante que imports relativos funcionem independente de onde o script é chamado
sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont

from database.db import init_db
from services.scheduler import iniciar as iniciar_scheduler, parar as parar_scheduler
from ui.main_window import MainWindow
from ui.estilos import QSS_BASE


def main():
    init_db()

    app = QApplication(sys.argv)
    app.setApplicationName("Dashboard Cupons SBD")
    app.setFont(QFont("Segoe UI", 11))
    app.setStyleSheet(QSS_BASE)

    iniciar_scheduler()

    window = MainWindow()
    window.show()

    exit_code = app.exec()

    parar_scheduler()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
