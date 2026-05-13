CORES = {
    'bg':          '#0f0f1a',
    'bg_painel':   '#1a1a2e',
    'bg_card':     '#16213e',
    'acento':      '#e94560',
    'acento2':     '#0f3460',
    'texto':       '#eaeaea',
    'texto_sub':   '#888',
    'borda':       '#2a2a4a',
    'verde':       '#2ecc71',
    'amarelo':     '#f39c12',
    'vermelho':    '#e74c3c',
    'azul':        '#3498db',
    'cinza':       '#555',
}

STATUS_COR = {
    'Enviado':        '#3498db',
    'Pendente':       '#f39c12',
    'Cupom recebido': '#2ecc71',
    'OC vinculada':   '#9b59b6',
    'Usado':          '#555',
}

QSS_BASE = f"""
QMainWindow, QWidget {{
    background-color: {CORES['bg']};
    color: {CORES['texto']};
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 13px;
}}
QTabWidget::pane {{
    border: 1px solid {CORES['borda']};
    background: {CORES['bg_painel']};
}}
QTabBar::tab {{
    background: {CORES['bg_card']};
    color: {CORES['texto_sub']};
    padding: 10px 22px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-size: 13px;
}}
QTabBar::tab:selected {{
    background: {CORES['acento']};
    color: #fff;
    font-weight: bold;
}}
QPushButton {{
    background-color: {CORES['acento']};
    color: #fff;
    border: none;
    border-radius: 6px;
    padding: 8px 20px;
    font-size: 13px;
    font-weight: bold;
}}
QPushButton:hover {{
    background-color: #c73652;
}}
QPushButton:disabled {{
    background-color: {CORES['cinza']};
    color: #999;
}}
QPushButton#btn_secundario {{
    background-color: {CORES['acento2']};
}}
QPushButton#btn_secundario:hover {{
    background-color: #0a2a50;
}}
QPushButton#btn_verde {{
    background-color: {CORES['verde']};
    color: #111;
}}
QPushButton#btn_amarelo {{
    background-color: {CORES['amarelo']};
    color: #111;
}}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
    background-color: {CORES['bg_card']};
    color: {CORES['texto']};
    border: 1px solid {CORES['borda']};
    border-radius: 5px;
    padding: 6px 10px;
    font-size: 13px;
}}
QLineEdit:focus, QComboBox:focus {{
    border-color: {CORES['acento']};
}}
QComboBox QAbstractItemView {{
    background: {CORES['bg_card']};
    color: {CORES['texto']};
    selection-background-color: {CORES['acento']};
}}
QTableWidget {{
    background-color: {CORES['bg_card']};
    color: {CORES['texto']};
    gridline-color: {CORES['borda']};
    border: 1px solid {CORES['borda']};
    border-radius: 4px;
}}
QTableWidget::item:selected {{
    background-color: {CORES['acento2']};
}}
QHeaderView::section {{
    background-color: {CORES['bg_painel']};
    color: {CORES['texto']};
    padding: 8px;
    border: none;
    border-bottom: 2px solid {CORES['acento']};
    font-weight: bold;
    font-size: 12px;
}}
QScrollBar:vertical {{
    background: {CORES['bg_card']};
    width: 10px;
    border-radius: 5px;
}}
QScrollBar::handle:vertical {{
    background: {CORES['borda']};
    border-radius: 5px;
}}
QLabel#titulo {{
    font-size: 18px;
    font-weight: bold;
    color: {CORES['acento']};
}}
QLabel#subtitulo {{
    font-size: 13px;
    color: {CORES['texto_sub']};
}}
QGroupBox {{
    border: 1px solid {CORES['borda']};
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 10px;
    color: {CORES['texto_sub']};
    font-size: 12px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 6px;
    color: {CORES['acento']};
    font-weight: bold;
}}
"""
