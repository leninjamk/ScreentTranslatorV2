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
        
        self.drag_position = QPoint()
        self.init_ui()

    def init_ui(self):
        # Janela flutuante sem bordas que fica exatamente em cima da área selecionada
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Ajustar geometria para cobrir exatamente a seleção na tela (com um mínimo para legibilidade)
        x = self.selection_rect.x()
        y = self.selection_rect.y()
        w = max(self.selection_rect.width(), 200)
        h = max(self.selection_rect.height(), 100)
        
        # Adicionar uma folga nas bordas para o texto não ficar colado nas margens da seleção
        self.setGeometry(x - 4, y - 4, w + 8, h + 8)
        
        container = QWidget(self)
        container.setObjectName("Container")
        # Estilo moderno e escuro, cobrindo o texto original
        container.setStyleSheet("""
            QWidget#Container {
                background-color: #111115;
                border: 2px solid #00a2e8;
                border-radius: 8px;
            }
            QLabel#TransText {
                color: #ffffff;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 13px;
                padding: 4px;
            }
            QPushButton#CloseBtn {
                background-color: #ef4444;
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 9px;
                font-weight: bold;
                padding: 2px 5px;
            }
            QPushButton#CloseBtn:hover {
                background-color: #f87171;
            }
            QPushButton#CopyBtn {
                background-color: #27272a;
                color: #e4e4e7;
                border: 1px solid #3f3f46;
                border-radius: 4px;
                font-size: 9px;
                padding: 2px 5px;
            }
            QPushButton#CopyBtn:hover {
                background-color: #3f3f46;
            }
        """)

        # Adicionar sombra sutil
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(0, 0, 0, 150))
        shadow.setOffset(0, 3)
        container.setGraphicsEffect(shadow)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(8, 6, 8, 8)
        
        # Barra de ferramentas miniatura no topo da área traduzida
        top_bar = QHBoxLayout()
        top_bar.setSpacing(4)
        
        # Pequena label mostrando o idioma
        lang_indicator = QLabel(self.target_lang_code.upper())
        lang_indicator.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lang_indicator.setStyleSheet("color: #00a2e8;")
        top_bar.addWidget(lang_indicator)
        
        top_bar.addStretch()
        
        # Botão copiar
        copy_btn = QPushButton("Copiar")
        copy_btn.setObjectName("CopyBtn")
        copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_btn.clicked.connect(self.copy_translation)
        top_bar.addWidget(copy_btn)
        
        # Botão fechar
        close_btn = QPushButton("✕")
        close_btn.setObjectName("CloseBtn")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.close)
        top_bar.addWidget(close_btn)
        
        container_layout.addLayout(top_bar)
        
        # Texto Traduzido (usando ScrollArea caso seja grande)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 2, 0, 0)
        
        self.trans_label = QLabel(self.translated_text)
        self.trans_label.setObjectName("TransText")
        self.trans_label.setWordWrap(True)
        self.trans_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        scroll_layout.addWidget(self.trans_label)
        
        scroll.setWidget(scroll_content)
        container_layout.addWidget(scroll)
        
        main_layout.addWidget(container)

    def copy_translation(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.translated_text)
        
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()


class SettingsWindow(QWidget):
    start_capture_signal = Signal()
    config_saved = Signal(str, str, str) # ocr_lang_tag, target_lang_code, shortcut_str

    def __init__(self, ocr_langs, current_ocr, current_target, current_shortcut="Alt+Shift+S", parent_app=None):
        super().__init__()
        self.ocr_langs = ocr_langs
        self.current_ocr = current_ocr
        self.current_target = current_target
        self.current_shortcut = current_shortcut
        self.parent_app = parent_app
        
        self.init_ui()

    def init_ui(self):
        # Janela de configurações clássica com barra de título
        self.setWindowTitle("Settings - ScreenTranslator")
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
        
        # Sidebar com as abas idênticas às capturas
        self.sidebar = QListWidget()
        self.sidebar.setFixedWidth(150)
        self.sidebar.addItem("General")
        self.sidebar.addItem("Recognition")
        self.sidebar.addItem("Correction")
        self.sidebar.addItem("Translation")
        self.sidebar.addItem("Representation")
        self.sidebar.addItem("Diagnostics")
        self.sidebar.setCurrentRow(0)
        self.sidebar.currentRowChanged.connect(self.switch_tab)
        body_layout.addWidget(self.sidebar)
        
        self.stacked_pages = QStackedWidget()
        
        # --- TAB 1: GENERAL ---
        page_general = QWidget()
        layout_gen = QVBoxLayout(page_general)
        layout_gen.setContentsMargins(10, 0, 0, 0)
        
        lbl_info_gen = QLabel("This page contains general program settings")
        lbl_info_gen.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        layout_gen.addWidget(lbl_info_gen)
        layout_gen.addSpacing(10)
        
        # Shortcuts Frame
        grp_shortcuts = QFrame()
        grp_shortcuts.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Sunken)
        layout_sh = QVBoxLayout(grp_shortcuts)
        layout_sh.addWidget(QLabel("Shortcuts"))
        
        row_sh1 = QHBoxLayout()
        row_sh1.addWidget(QLabel("Capture:"))
        self.shortcut_input = QLineEdit()
        self.shortcut_input.setText(self.current_shortcut)
        row_sh1.addWidget(self.shortcut_input)
        layout_sh.addLayout(row_sh1)
        
        row_sh2 = QHBoxLayout()
        row_sh2.addWidget(QLabel("Repeat capture:"))
        sh2_val = QLineEdit("Ctrl+Alt+S")
        sh2_val.setEnabled(False)
        row_sh2.addWidget(sh2_val)
        layout_sh.addLayout(row_sh2)
        
        layout_gen.addWidget(grp_shortcuts)
        
        self.check_start_msg = QCheckBox("Show message on program start")
        self.check_start_msg.setChecked(True)
        layout_gen.addWidget(self.check_start_msg)
        
        self.check_run_start = QCheckBox("Run at system start")
        layout_gen.addWidget(self.check_run_start)
        
        self.check_portable = QCheckBox("Portable (store data in same folder)")
        layout_gen.addWidget(self.check_portable)
        
        layout_gen.addStretch()
        self.stacked_pages.addWidget(page_general)
        
        # --- TAB 2: RECOGNITION ---
        page_ocr = QWidget()
        layout_ocr = QVBoxLayout(page_ocr)
        layout_ocr.setContentsMargins(10, 0, 0, 0)
        
        lbl_info_ocr = QLabel("This page contains text recognition settings.")
        layout_ocr.addWidget(lbl_info_ocr)
        layout_ocr.addSpacing(10)
        
        row_ocr1 = QHBoxLayout()
        row_ocr1.addWidget(QLabel("Default language:"))
        self.ocr_combo = QComboBox()
        for name, tag in self.ocr_langs:
            self.ocr_combo.addItem(name, tag)
        idx = self.ocr_combo.findData(self.current_ocr)
        if idx != -1:
            self.ocr_combo.setCurrentIndex(idx)
        row_ocr1.addWidget(self.ocr_combo)
        layout_ocr.addLayout(row_ocr1)
        
        layout_ocr.addStretch()
        self.stacked_pages.addWidget(page_ocr)
        
        # --- TAB 3: CORRECTION ---
        page_corr = QWidget()
        layout_corr = QVBoxLayout(page_corr)
        layout_corr.setContentsMargins(10, 0, 0, 0)
        layout_corr.addWidget(QLabel("This page contains recognized text correction settings."))
        self.check_auto_corr = QCheckBox("Use auto corrections (hunspell)")
        layout_corr.addWidget(self.check_auto_corr)
        layout_corr.addStretch()
        self.stacked_pages.addWidget(page_corr)
        
        # --- TAB 4: TRANSLATION ---
        page_trans = QWidget()
        layout_trans = QVBoxLayout(page_trans)
        layout_trans.setContentsMargins(10, 0, 0, 0)
        
        lbl_info_trans = QLabel("This page contains settings related to translation.")
        layout_trans.addWidget(lbl_info_trans)
        
        self.check_trans_enable = QCheckBox("Translate text")
        self.check_trans_enable.setChecked(True)
        layout_trans.addWidget(self.check_trans_enable)
        
        row_tr1 = QHBoxLayout()
        row_tr1.addWidget(QLabel("Language (Destino):"))
        self.target_combo = QComboBox()
        languages = {
            "Portuguese": "pt",
            "English": "en",
            "Spanish": "es",
            "French": "fr",
            "German": "de",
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
        
        # --- TAB 5: REPRESENTATION ---
        page_repr = QWidget()
        layout_repr = QVBoxLayout(page_repr)
        layout_repr.setContentsMargins(10, 0, 0, 0)
        layout_repr.addWidget(QLabel("This page contains result representation settings"))
        
        repr_info = QLabel("<b>Substituição no Local:</b> Ativada por padrão.<br>"
                           "A tradução é exibida em uma camada flutuante exatamente sobre o texto selecionado na tela.")
        layout_repr.addWidget(repr_info)
        layout_repr.addStretch()
        self.stacked_pages.addWidget(page_repr)
        
        # --- TAB 6: DIAGNOSTICS & LOGS ---
        page_logs = QWidget()
        layout_logs = QVBoxLayout(page_logs)
        layout_logs.setContentsMargins(10, 0, 0, 0)
        layout_logs.addWidget(QLabel("Logs & Diagnostics"))
        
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
        self.btn_capture = QPushButton("Capture")
        self.btn_capture.clicked.connect(self.on_capture_clicked)
        
        self.btn_save = QPushButton("Save Settings")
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
        
        self.config_saved.emit(ocr_lang, target_lang, shortcut)
        self.add_log(f"[Config] Saved: OCR={ocr_lang}, Target={target_lang}, Hotkey={shortcut}")
        
        self.btn_save.setText("Saved! ✓")
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1500, lambda: (
            self.btn_save.setText("Save Settings")
        ))
