import sys
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint, Signal, QRect
from PySide6.QtGui import QColor, QFont, QCursor, QIcon
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QTextEdit, QPushButton, QComboBox, QGraphicsDropShadowEffect,
                             QApplication, QFrame, QScrollArea, QListWidget, QListWidgetItem,
                             QStackedWidget, QLineEdit, QCheckBox)

class ResultCard(QWidget):
    def __init__(self, original_text, translated_text, target_lang_code, selection_rect, parent_app=None):
        super().__init__()
        self.original_text = original_text
        self.translated_text = translated_text
        self.target_lang_code = target_lang_code
        self.selection_rect = selection_rect # QRect da seleção original
        self.parent_app = parent_app
        
        self.init_ui()

    def init_ui(self):
        # Janela flutuante sem bordas que fica exatamente em cima da área selecionada
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Ajustar geometria para cobrir exatamente a seleção na tela (com largura mínima de 120px para leitura)
        x = self.selection_rect.x()
        y = self.selection_rect.y()
        w = max(self.selection_rect.width(), 120)
        h = self.selection_rect.height()
        
        self.setGeometry(x, y, w, h)
        
        # Container principal
        self.container = QWidget(self)
        self.container.setObjectName("Container")
        
        # Estilo escuro opaco/semi-transparente para tampar o texto original
        self.container.setStyleSheet("""
            QWidget#Container {
                background-color: rgba(20, 20, 25, 245); /* Cobre o inglês original */
                border: 1px solid #00a2e8;
                border-radius: 4px;
            }
            QLabel#TransText {
                color: #00ffcc; /* Ciano/Verde neon moderno */
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 11px;
                font-weight: bold;
                padding: 2px;
            }
        """)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.container)
        
        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(4, 4, 4, 4)
        
        # Texto Traduzido ocupando 100% da área do balão
        self.trans_label = QLabel(self.translated_text, self.container)
        self.trans_label.setObjectName("TransText")
        self.trans_label.setWordWrap(True)
        self.trans_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        container_layout.addWidget(self.trans_label)

    def mousePressEvent(self, event):
        # Clique simples em qualquer lugar: copia a tradução para a área de transferência e fecha o balão
        if event.button() == Qt.MouseButton.LeftButton:
            clipboard = QApplication.clipboard()
            clipboard.setText(self.translated_text)
            self.close()
            event.accept()


class SettingsWindow(QWidget):
    start_capture_signal = Signal()
    config_saved = Signal(str, str, str, str, str, str) # ocr_lang_tag, target_lang_code, shortcut_str, repeat_shortcut_str, ocr_engine, ocr_api_key

    def __init__(self, ocr_langs, current_ocr, current_target, current_shortcut="Alt+Shift+S", current_repeat="Ctrl+Alt+S", current_engine="local", current_api_key="", parent_app=None):
        super().__init__()
        self.ocr_langs = ocr_langs
        self.current_ocr = current_ocr
        self.current_target = current_target
        self.current_shortcut = current_shortcut
        self.current_repeat = current_repeat
        self.current_engine = current_engine
        self.current_api_key = current_api_key
        self.parent_app = parent_app
        
        self.init_ui()

    def init_ui(self):
        # Janela de configurações clássica com barra de título
        self.setWindowTitle("Configurações - ScreenTranslator")
        self.resize(680, 520)
        
        screen = QApplication.screenAt(QCursor.pos())
        if screen:
            screen_geo = screen.geometry()
            self.move(
                screen_geo.x() + (screen_geo.width() - self.width()) // 2,
                screen_geo.y() + (screen_geo.height() - self.height()) // 2
            )

        container = QWidget(self)
        container.setObjectName("Container")
        container.setStyleSheet("""
            QWidget#Container {
                background-color: #f0f0f0;
            }
            QLabel {
                color: #000000;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 12px;
            }
            QPushButton {
                background-color: #e1e1e1;
                color: black;
                border: 1px solid #adadad;
                border-radius: 3px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 12px;
                padding: 5px 15px;
            }
            QPushButton:hover {
                background-color: #e5f1fb;
                border-color: #0078d7;
            }
            QComboBox {
                background-color: #ffffff;
                border: 1px solid #7a7a7a;
                border-radius: 2px;
                color: black;
                font-family: 'Segoe UI', Arial, sans-serif;
                padding: 4px;
            }
            QLineEdit {
                background-color: #ffffff;
                border: 1px solid #7a7a7a;
                border-radius: 2px;
                color: black;
                font-family: 'Segoe UI', Arial, sans-serif;
                padding: 4px;
            }
            QCheckBox {
                color: black;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 12px;
            }
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #7a7a7a;
                color: black;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 12px;
            }
            QListWidget::item {
                padding: 6px;
            }
            QListWidget::item:selected {
                background-color: #0078d7;
                color: white;
            }
            QTextEdit#LogArea {
                background-color: #ffffff;
                border: 1px solid #7a7a7a;
                color: black;
                font-family: 'Consolas', monospace;
                font-size: 11px;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        content_layout = QVBoxLayout(container)
        content_layout.setContentsMargins(15, 15, 15, 15)
        
        body_layout = QHBoxLayout()
        
        # Sidebar com as abas traduzidas
        self.sidebar = QListWidget()
        self.sidebar.setFixedWidth(150)
        self.sidebar.addItem("Geral")
        self.sidebar.addItem("Reconhecimento (OCR)")
        self.sidebar.addItem("Correção")
        self.sidebar.addItem("Tradução")
        self.sidebar.addItem("Aparência")
        self.sidebar.addItem("Diagnóstico / Logs")
        self.sidebar.setCurrentRow(0)
        self.sidebar.currentRowChanged.connect(self.switch_tab)
        body_layout.addWidget(self.sidebar)
        
        self.stacked_pages = QStackedWidget()
        
        # --- TAB 1: GERAL ---
        page_general = QWidget()
        layout_gen = QVBoxLayout(page_general)
        layout_gen.setContentsMargins(10, 0, 0, 0)
        
        lbl_info_gen = QLabel("Esta página contém as configurações gerais do programa.")
        lbl_info_gen.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        layout_gen.addWidget(lbl_info_gen)
        layout_gen.addSpacing(10)
        
        # Frame de Atalhos
        grp_shortcuts = QFrame()
        grp_shortcuts.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Sunken)
        layout_sh = QVBoxLayout(grp_shortcuts)
        layout_sh.addWidget(QLabel("Atalhos de Teclado Globais"))
        
        row_sh1 = QHBoxLayout()
        row_sh1.addWidget(QLabel("Capturar Tela (Selecionar Área):"))
        self.shortcut_input = QLineEdit()
        self.shortcut_input.setText(self.current_shortcut)
        row_sh1.addWidget(self.shortcut_input)
        layout_sh.addLayout(row_sh1)
        
        row_sh2 = QHBoxLayout()
        row_sh2.addWidget(QLabel("Repetir última captura:"))
        self.repeat_shortcut_input = QLineEdit()
        self.repeat_shortcut_input.setText(self.current_repeat)
        row_sh2.addWidget(self.repeat_shortcut_input)
        layout_sh.addLayout(row_sh2)
        
        layout_gen.addWidget(grp_shortcuts)
        
        self.check_start_msg = QCheckBox("Exibir mensagem informativa ao iniciar")
        self.check_start_msg.setChecked(True)
        layout_gen.addWidget(self.check_start_msg)
        
        self.check_run_start = QCheckBox("Iniciar com o Windows")
        layout_gen.addWidget(self.check_run_start)
        
        self.check_portable = QCheckBox("Modo Portátil (salvar preferências na mesma pasta)")
        layout_gen.addWidget(self.check_portable)
        
        layout_gen.addStretch()
        self.stacked_pages.addWidget(page_general)
        
        # --- TAB 2: RECONHECIMENTO ---
        page_ocr = QWidget()
        layout_ocr = QVBoxLayout(page_ocr)
        layout_ocr.setContentsMargins(10, 0, 0, 0)
        
        lbl_info_ocr = QLabel("Configurações do motor de reconhecimento óptico de caracteres (OCR).")
        layout_ocr.addWidget(lbl_info_ocr)
        layout_ocr.addSpacing(10)
        
        row_ocr_engine = QHBoxLayout()
        row_ocr_engine.addWidget(QLabel("Motor de OCR:"))
        self.engine_combo = QComboBox()
        self.engine_combo.addItem("Local (Rápido, Offline)", "local")
        self.engine_combo.addItem("Online (Auto-Detect, Sem Instalar Nada)", "online")
        idx_eng = self.engine_combo.findData(self.current_engine)
        if idx_eng != -1:
            self.engine_combo.setCurrentIndex(idx_eng)
        row_ocr_engine.addWidget(self.engine_combo)
        layout_ocr.addLayout(row_ocr_engine)
        
        row_ocr_key = QHBoxLayout()
        row_ocr_key.addWidget(QLabel("Chave de API OCR.space (Opcional):"))
        self.ocr_key_input = QLineEdit()
        self.ocr_key_input.setText(self.current_api_key)
        self.ocr_key_input.setPlaceholderText("Deixe em branco para usar a chave pública padrão")
        row_ocr_key.addWidget(self.ocr_key_input)
        layout_ocr.addLayout(row_ocr_key)
        
        row_ocr1 = QHBoxLayout()
        row_ocr1.addWidget(QLabel("Idioma Local de Leitura (Se usar motor Local):"))
        self.ocr_combo = QComboBox()
        for name, tag in self.ocr_langs:
            self.ocr_combo.addItem(name, tag)
        idx = self.ocr_combo.findData(self.current_ocr)
        if idx != -1:
            self.ocr_combo.setCurrentIndex(idx)
        row_ocr1.addWidget(self.ocr_combo)
        layout_ocr.addLayout(row_ocr1)
        
        layout_ocr.addSpacing(15)
        
        ocr_help = QLabel(
            "💡 <b>Como ler outros idiomas (Espanhol, Japonês, etc)?</b><br>"
            "Este programa utiliza o motor de OCR nativo do Windows para máxima velocidade, segurança e privacidade offline.<br>"
            "Se o idioma que você quer ler não estiver aparecendo na lista acima, você pode instalá-lo no Windows:<br>"
            "1. Abra as <b>Configurações do Windows</b> (Win+I).<br>"
            "2. Vá em <b>Hora e Idioma</b> -> <b>Idioma e Região</b>.<br>"
            "3. Clique em <b>Adicionar um idioma</b>.<br>"
            "4. Procure e escolha o idioma desejado (ex: Japonês, Espanhol).<br>"
            "5. Avance e certifique-se de marcar a opção <b>'Reconhecimento Óptico de Caracteres (OCR)'</b>.<br>"
            "6. Após o Windows terminar o download, feche e abra o ScreenTranslator. O novo idioma estará disponível para seleção!"
        )
        ocr_help.setWordWrap(True)
        ocr_help.setStyleSheet("""
            background-color: #e5f1fb;
            border: 1px solid #b8d6f4;
            border-radius: 5px;
            padding: 8px;
            color: #004085;
            font-size: 11px;
        """)
        layout_ocr.addWidget(ocr_help)
        
        layout_ocr.addStretch()
        self.stacked_pages.addWidget(page_ocr)
        
        # --- TAB 3: CORREÇÃO ---
        page_corr = QWidget()
        layout_corr = QVBoxLayout(page_corr)
        layout_corr.setContentsMargins(10, 0, 0, 0)
        layout_corr.addWidget(QLabel("Esta página contém opções de correção gramatical após a leitura."))
        self.check_auto_corr = QCheckBox("Usar correções automáticas de dicionário (hunspell)")
        layout_corr.addWidget(self.check_auto_corr)
        layout_corr.addStretch()
        self.stacked_pages.addWidget(page_corr)
        
        # --- TAB 4: TRADUÇÃO ---
        page_trans = QWidget()
        layout_trans = QVBoxLayout(page_trans)
        layout_trans.setContentsMargins(10, 0, 0, 0)
        
        lbl_info_trans = QLabel("Configurações do serviço de tradução automática do texto.")
        layout_trans.addWidget(lbl_info_trans)
        
        self.check_trans_enable = QCheckBox("Traduzir texto automaticamente")
        self.check_trans_enable.setChecked(True)
        layout_trans.addWidget(self.check_trans_enable)
        
        row_tr1 = QHBoxLayout()
        row_tr1.addWidget(QLabel("Traduzir para (Destino):"))
        self.target_combo = QComboBox()
        languages = {
            "Português (Brasil)": "pt",
            "Inglês": "en",
            "Espanhol": "es",
            "Francês": "fr",
            "Alemão": "de",
            "Italian": "it",
            "Japanese": "ja",
            "Korean": "ko",
            "Chinese": "zh-CN"
        }
        for name, code in languages.items():
            self.target_combo.addItem(name, code)
        idx = self.target_combo.findData(self.current_target)
        if idx != -1:
            self.target_combo.setCurrentIndex(idx)
        row_tr1.addWidget(self.target_combo)
        layout_trans.addLayout(row_tr1)
        
        layout_trans.addStretch()
        self.stacked_pages.addWidget(page_trans)
        
        # --- TAB 5: APARÊNCIA ---
        page_repr = QWidget()
        layout_repr = QVBoxLayout(page_repr)
        layout_repr.setContentsMargins(10, 0, 0, 0)
        layout_repr.addWidget(QLabel("Esta página contém as configurações de exibição do resultado."))
        
        repr_info = QLabel("<b>Substituição no Local:</b> Ativada por padrão.<br>"
                           "A tradução é exibida em uma camada flutuante exatamente sobre o texto selecionado na tela.<br>"
                           "Dê <b>Clique Duplo</b> na tradução para copiá-la para a área de transferência e fechar o balão.")
        layout_repr.addWidget(repr_info)
        layout_repr.addStretch()
        self.stacked_pages.addWidget(page_repr)
        
        # --- TAB 6: DIAGNÓSTICO & LOGS ---
        page_logs = QWidget()
        layout_logs = QVBoxLayout(page_logs)
        layout_logs.setContentsMargins(10, 0, 0, 0)
        layout_logs.addWidget(QLabel("Painel de Diagnóstico e Logs"))
        
        self.log_area = QTextEdit()
        self.log_area.setObjectName("LogArea")
        self.log_area.setReadOnly(True)
        self.log_area.setPlainText("Iniciado.\n")
        layout_logs.addWidget(self.log_area)
        
        self.stacked_pages.addWidget(page_logs)
        
        body_layout.addWidget(self.stacked_pages, 1)
        content_layout.addLayout(body_layout)
        
        # Botões inferiores
        bottom_bar = QHBoxLayout()
        self.btn_capture = QPushButton("Capturar Tela")
        self.btn_capture.clicked.connect(self.on_capture_clicked)
        
        self.btn_save = QPushButton("Salvar Configurações")
        self.btn_save.clicked.connect(self.save_settings)
        
        bottom_bar.addWidget(self.btn_capture)
        bottom_bar.addStretch()
        bottom_bar.addWidget(self.btn_save)
        content_layout.addLayout(bottom_bar)
        
        main_layout.addWidget(container)
        
    def switch_tab(self, row):
        self.stacked_pages.setCurrentIndex(row)
        
    def add_log(self, text):
        self.log_area.append(text)
        
    def on_capture_clicked(self):
        self.hide()
        self.start_capture_signal.emit()
        
    def save_settings(self):
        ocr_lang = self.ocr_combo.currentData()
        target_lang = self.target_combo.currentData()
        shortcut = self.shortcut_input.text().strip()
        repeat_shortcut = self.repeat_shortcut_input.text().strip()
        ocr_engine = self.engine_combo.currentData()
        ocr_api_key = self.ocr_key_input.text().strip()
        
        self.config_saved.emit(ocr_lang, target_lang, shortcut, repeat_shortcut, ocr_engine, ocr_api_key)
        self.add_log(f"[Config] Salvo: OCR={ocr_lang}, Destino={target_lang}, Captura={shortcut}, Repetição={repeat_shortcut}, Motor={ocr_engine}")
        
        self.btn_save.setText("Salvo! ✓")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500, lambda: self.btn_save.setText("Salvar Configurações"))
