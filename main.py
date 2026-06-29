import sys
import os
import traceback
from PySide6.QtCore import Qt, QObject, Signal, QThread
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QAction
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QMessageBox
from pynput import keyboard

from capture import ScreenCaptureWidget
from translator import perform_ocr, translate_text, get_available_ocr_languages
from ui_components import ResultCard, SettingsWindow

# Helper para converter strings como "Ctrl+Alt+T" para o formato do pynput "<ctrl>+<alt>+t"
def to_pynput_format(shortcut_str):
    parts = shortcut_str.lower().split('+')
    result_parts = []
    for part in parts:
        part = part.strip()
        if part in ['ctrl', 'alt', 'shift', 'cmd', 'win']:
            result_parts.append(f"<{part}>")
        else:
            result_parts.append(part)
    return '+'.join(result_parts)

# Helper para passar o comando do atalho de teclado para a thread principal
class HotkeySignal(QObject):
    trigger = Signal()

# Thread para executar o OCR e a Tradução em segundo plano
class TranslationWorker(QThread):
    finished = Signal(str, str, str, object)  # original_text, translated_text, lang_code, selection_rect
    log_signal = Signal(str)

    def __init__(self, image, ocr_lang, target_lang, selection_rect):
        super().__init__()
        self.image = image
        self.ocr_lang = ocr_lang
        self.target_lang = target_lang
        self.selection_rect = selection_rect

    def run(self):
        try:
            self.log_signal.emit("[OCR] Iniciando OCR nativo...")
            original_text = perform_ocr(self.image, self.ocr_lang)
            
            if original_text.strip():
                self.log_signal.emit(f"[OCR] Sucesso! Texto detectado ({len(original_text)} caracteres): '{original_text[:50]}...'")
                self.log_signal.emit(f"[Tradutor] Solicitando tradução para '{self.target_lang}'...")
                translated_text = translate_text(original_text, self.target_lang)
                self.log_signal.emit("[Tradutor] Tradução concluída com sucesso.")
            else:
                self.log_signal.emit("[OCR] Aviso: Nenhum texto foi detectado na imagem selecionada!")
                translated_text = "Nenhum texto detectado na imagem."
            
            self.finished.emit(original_text, translated_text, self.target_lang, self.selection_rect)
        except Exception as e:
            err_msg = f"Erro no processamento: {str(e)}\n{traceback.format_exc()}"
            self.log_signal.emit(f"[Erro] {err_msg}")
            self.finished.emit("", f"Erro no processamento da tradução:\n{e}", self.target_lang, self.selection_rect)

class ScreenTranslatorApp(QObject):
    def __init__(self):
        super().__init__()
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        
        # Carregar configurações iniciais
        self.ocr_lang = ""      # Padrão do sistema
        self.target_lang = "pt" # Padrão: Português
        self.shortcut_str = "Alt+Shift+S"
        
        self.active_cards = []
        self.capture_widget = None
        self.worker = None
        self.hotkey_listener = None

        self.hotkey_helper = HotkeySignal()
        self.hotkey_helper.trigger.connect(self.start_capture)

        self.ocr_languages = get_available_ocr_languages()

        self.settings_window = SettingsWindow(
            self.ocr_languages, self.ocr_lang, self.target_lang, self.shortcut_str, self
        )
        self.settings_window.start_capture_signal.connect(self.start_capture)
        self.settings_window.config_saved.connect(self.update_config)

        self.setup_tray()
        self.update_hotkey()

    def update_config(self, ocr_lang_tag, target_lang_code, shortcut_str):
        self.ocr_lang = ocr_lang_tag
        self.target_lang = target_lang_code
        if shortcut_str and shortcut_str != self.shortcut_str:
            self.shortcut_str = shortcut_str
            self.update_hotkey()

    def generate_icon(self):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        painter.setBrush(QColor(0, 162, 232))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(4, 4, 56, 56, 16, 16)
        
        painter.setPen(QColor(255, 255, 255))
        font = QFont("Segoe UI", 36, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "T")
        
        painter.end()
        return QIcon(pixmap)

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(self.generate_icon())
        self.tray_icon.setToolTip("Tradutor de Tela")
        
        self.rebuild_tray_menu()
        self.tray_icon.show()
        
        self.tray_icon.activated.connect(self.on_tray_activated)

    def rebuild_tray_menu(self):
        menu = QMenu()
        
        capture_action = QAction(f"Capture ({self.shortcut_str})", self)
        capture_action.triggered.connect(self.start_capture)
        menu.addAction(capture_action)
        
        repeat_action = QAction("Repeat capture (Ctrl+Alt+S)", self)
        repeat_action.setEnabled(False)
        menu.addAction(repeat_action)
        
        menu.addSeparator()
        
        config_action = QAction("Settings (Configurações)", self)
        config_action.triggered.connect(self.show_settings)
        menu.addAction(config_action)
        
        exit_action = QAction("Quit (Sair)", self)
        exit_action.triggered.connect(self.exit_app)
        menu.addAction(exit_action)
        
        self.tray_icon.setContextMenu(menu)

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick or reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_settings()

    def show_settings(self):
        self.settings_window.show()
        self.settings_window.activateWindow()

    def update_hotkey(self):
        if self.hotkey_listener:
            try:
                self.hotkey_listener.stop()
            except Exception:
                pass
        
        pynput_shortcut = to_pynput_format(self.shortcut_str)
        self.settings_window.add_log(f"[Atalho] Registrando atalho global: {pynput_shortcut}")
        
        try:
            self.hotkey_listener = keyboard.GlobalHotKeys({
                pynput_shortcut: self.on_hotkey_triggered
            })
            self.hotkey_listener.start()
            self.rebuild_tray_menu()
        except Exception as e:
            self.settings_window.add_log(f"[Atalho] Erro ao registrar atalho '{self.shortcut_str}': {e}")

    def on_hotkey_triggered(self):
        self.hotkey_helper.trigger.emit()

    def start_capture(self):
        if self.capture_widget is not None:
            return
            
        self.settings_window.add_log("[App] Iniciando captura de tela...")
        self.capture_widget = ScreenCaptureWidget()
        self.capture_widget.capture_completed.connect(self.on_capture_completed)
        self.capture_widget.show()

    def on_capture_completed(self, image, selection_rect):
        self.capture_widget = None
        if image is None:
            self.settings_window.add_log("[App] Seleção de área cancelada.")
            self.show_settings()
            return
            
        self.settings_window.add_log(f"[App] Imagem capturada ({image.size[0]}x{image.size[1]}px). Processando...")
        
        self.worker = TranslationWorker(image, self.ocr_lang, self.target_lang, selection_rect)
        self.worker.log_signal.connect(self.settings_window.add_log)
        self.worker.finished.connect(self.show_result)
        self.worker.start()

    def show_result(self, original_text, translated_text, lang_code, selection_rect):
        # Mostra as configurações
        self.show_settings()
        
        card = ResultCard(original_text, translated_text, lang_code, selection_rect, self)
        card.show()
        self.active_cards.append(card)
        card.destroyed.connect(lambda: self.active_cards.remove(card) if card in self.active_cards else None)

    def retranslate(self, card_widget, original_text, new_lang_code):
        self.target_lang = new_lang_code
        self.settings_window.add_log(f"[Tradutor] Re-traduzindo texto para: {new_lang_code}")
        
        # Para retraduzir, usamos None na imagem e passamos o selection_rect atual do card
        self.worker = TranslationWorker(None, self.ocr_lang, new_lang_code, card_widget.selection_rect)
        
        def retranslate_run():
            translated = translate_text(original_text, new_lang_code)
            self.worker.finished.emit(original_text, translated, new_lang_code, card_widget.selection_rect)
            
        self.worker.run = retranslate_run
        
        def update_card(orig, trans, code, rect):
            card_widget.trans_label.setText(trans)
            card_widget.translated_text = trans
            card_widget.target_lang_code = code
            self.settings_window.add_log("[Tradutor] Re-tradução concluída.")
            
        self.worker.finished.connect(update_card)
        self.worker.start()

    def exit_app(self):
        if self.hotkey_listener:
            self.hotkey_listener.stop()
        self.tray_icon.hide()
        self.app.quit()

    def run(self):
        self.show_settings()
        sys.exit(self.app.exec())

if __name__ == "__main__":
    app = ScreenTranslatorApp()
    app.run()
