import sys
import os
import io
import traceback
from PySide6.QtCore import Qt, QObject, Signal, QThread, QRect
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QAction
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QMessageBox
from pynput import keyboard
from PIL import Image

from capture import ScreenCaptureWidget
from translator import perform_ocr, translate_text, get_available_ocr_languages, perform_online_ocr
from ui_components import ResultCard, SettingsWindow
from config import load_config, save_config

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

    def __init__(self, image, ocr_lang, target_lang, selection_rect, ocr_engine="local", ocr_api_key=""):
        super().__init__()
        self.image = image
        self.ocr_lang = ocr_lang
        self.target_lang = target_lang
        self.selection_rect = selection_rect
        self.ocr_engine = ocr_engine
        self.ocr_api_key = ocr_api_key

    def run(self):
        try:
            # Se a imagem for None, usamos um fluxo de retradução sem OCR
            if self.image is not None:
                if self.ocr_engine == "online":
                    self.log_signal.emit("[OCR] Iniciando OCR Online (Auto-Detect)...")
                    original_text = perform_online_ocr(self.image, self.ocr_api_key)
                else:
                    self.log_signal.emit("[OCR] Iniciando OCR local nativo...")
                    original_text = perform_ocr(self.image, self.ocr_lang)
            else:
                original_text = ""

            if original_text.strip() and not original_text.startswith("Erro no OCR Online") and not original_text.startswith("Erro de conexão"):
                self.log_signal.emit(f"[OCR] Sucesso! Texto detectado ({len(original_text)} caracteres): '{original_text[:50]}...'")
                self.log_signal.emit(f"[Tradutor] Solicitando tradução para '{self.target_lang}'...")
                translated_text = translate_text(original_text, self.target_lang)
                self.log_signal.emit("[Tradutor] Tradução concluída com sucesso.")
            else:
                if self.image is not None:
                    if original_text.startswith("Erro no OCR Online") or original_text.startswith("Erro de conexão"):
                        self.log_signal.emit(f"[OCR] {original_text}")
                        translated_text = original_text
                    else:
                        self.log_signal.emit("[OCR] Aviso: Nenhum texto foi detectado na imagem selecionada!")
                        translated_text = "Nenhum texto detectado na imagem."
                else:
                    translated_text = ""
            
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
        
        # Carregar configurações iniciais salvas em config.json
        self.config_data = load_config()
        self.ocr_lang = self.config_data["ocr_lang"]
        self.target_lang = self.config_data["target_lang"]
        self.shortcut_str = self.config_data["shortcut"]
        self.repeat_shortcut_str = self.config_data.get("repeat_shortcut", "Ctrl+Alt+S")
        self.ocr_engine = self.config_data.get("ocr_engine", "local")
        self.ocr_api_key = self.config_data.get("ocr_api_key", "")
        
        # Guardar a última área de captura para a função repetir captura
        self.last_rect = None
        
        self.active_cards = []
        self.capture_widget = None
        self.worker = None
        self.hotkey_listener = None

        # Sinalizadores para atalhos do teclado
        self.hotkey_helper = HotkeySignal()
        self.hotkey_helper.trigger.connect(self.start_capture)
        
        self.repeat_hotkey_helper = HotkeySignal()
        self.repeat_hotkey_helper.trigger.connect(self.start_repeat_capture)

        self.ocr_languages = get_available_ocr_languages()

        # Criar a Janela de Configurações principal
        self.settings_window = SettingsWindow(
            self.ocr_languages, self.ocr_lang, self.target_lang, self.shortcut_str, self.repeat_shortcut_str,
            self.ocr_engine, self.ocr_api_key, self
        )
        self.settings_window.start_capture_signal.connect(self.start_capture)
        self.settings_window.config_saved.connect(self.update_config)

        self.setup_tray()
        self.update_hotkey()

    def update_config(self, ocr_lang_tag, target_lang_code, shortcut_str, repeat_shortcut_str, ocr_engine, ocr_api_key):
        self.ocr_lang = ocr_lang_tag
        self.target_lang = target_lang_code
        self.shortcut_str = shortcut_str
        self.repeat_shortcut_str = repeat_shortcut_str
        self.ocr_engine = ocr_engine
        self.ocr_api_key = ocr_api_key
        
        # Salvar em config.json
        self.config_data["ocr_lang"] = ocr_lang_tag
        self.config_data["target_lang"] = target_lang_code
        self.config_data["shortcut"] = shortcut_str
        self.config_data["repeat_shortcut"] = repeat_shortcut_str
        self.config_data["ocr_engine"] = ocr_engine
        self.config_data["ocr_api_key"] = ocr_api_key
        save_config(self.config_data)
        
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
        
        capture_action = QAction(f"Capturar Tela ({self.shortcut_str})", self)
        capture_action.triggered.connect(self.start_capture)
        menu.addAction(capture_action)
        
        repeat_action = QAction(f"Repetir última captura ({self.repeat_shortcut_str})", self)
        repeat_action.triggered.connect(self.start_repeat_capture)
        if self.last_rect is None:
            repeat_action.setEnabled(False)
        menu.addAction(repeat_action)
        
        menu.addSeparator()
        
        config_action = QAction("Configurações", self)
        config_action.triggered.connect(self.show_settings)
        menu.addAction(config_action)
        
        exit_action = QAction("Sair", self)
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
        pynput_repeat = to_pynput_format(self.repeat_shortcut_str)
        self.settings_window.add_log(f"[Atalho] Registrando atalho de captura: {pynput_shortcut}")
        self.settings_window.add_log(f"[Atalho] Registrando atalho de repetição: {pynput_repeat}")
        
        try:
            self.hotkey_listener = keyboard.GlobalHotKeys({
                pynput_shortcut: self.on_hotkey_triggered,
                pynput_repeat: self.on_repeat_hotkey_triggered
            })
            self.hotkey_listener.start()
            self.rebuild_tray_menu()
        except Exception as e:
            self.settings_window.add_log(f"[Atalho] Erro ao registrar atalhos: {e}")

    def on_hotkey_triggered(self):
        self.hotkey_helper.trigger.emit()

    def on_repeat_hotkey_triggered(self):
        self.repeat_hotkey_helper.trigger.emit()

    def start_capture(self):
        if self.capture_widget is not None:
            return
            
        self.settings_window.add_log("[App] Iniciando captura de tela...")
        self.capture_widget = ScreenCaptureWidget()
        self.capture_widget.log_signal.connect(self.settings_window.add_log)
        self.capture_widget.capture_completed.connect(self.on_capture_completed)
        self.capture_widget.show()

    def start_repeat_capture(self):
        if self.last_rect is None:
            self.settings_window.add_log("[App] Erro: Nenhuma área anterior para repetir!")
            return
            
        self.settings_window.add_log("[App] Repetindo captura na área salva...")
        
        try:
            # Captura diretamente a área salva na tela sem mostrar o widget semitransparente
            screen = QApplication.primaryScreen()
            cropped_pixmap = screen.grabWindow(
                0, self.last_rect.x(), self.last_rect.y(), self.last_rect.width(), self.last_rect.height()
            )
            
            buffer = io.BytesIO()
            cropped_pixmap.toImage().save(buffer, "PNG")
            buffer.seek(0)
            pil_image = Image.open(buffer)
            pil_image.load()
            
            # Enviar para o processamento de OCR e Tradução (sem erro)
            self.on_capture_completed(pil_image, self.last_rect, "")
        except Exception as e:
            self.settings_window.add_log(f"[Erro App] Falha ao repetir captura: {e}")

    def on_capture_completed(self, image, selection_rect, error_msg=""):
        self.capture_widget = None
        try:
            if image is None:
                if error_msg and error_msg != "cancelado":
                    self.settings_window.add_log(f"[App] Falha na seleção: {error_msg}")
                else:
                    self.settings_window.add_log("[App] Seleção de área cancelada.")
                self.show_settings()
                return
                
            # Salvar a última área selecionada e habilitar o botão de repetição no menu
            self.last_rect = selection_rect
            self.rebuild_tray_menu()
            
            self.settings_window.add_log(f"[App] Imagem capturada ({image.size[0]}x{image.size[1]}px). Processando...")
            
            self.worker = TranslationWorker(image, self.ocr_lang, self.target_lang, selection_rect, self.ocr_engine, self.ocr_api_key)
            self.worker.log_signal.connect(self.settings_window.add_log)
            self.worker.finished.connect(self.show_result)
            self.worker.start()
        except Exception as e:
            self.settings_window.add_log(f"[Erro App] Falha ao processar captura: {e}")
            self.show_settings()

    def show_result(self, original_text, translated_text, lang_code, selection_rect):
        # Fechar qualquer balão flutuante ativo no mesmo local para evitar duplicados
        for card in list(self.active_cards):
            if card.selection_rect == selection_rect:
                card.close()
                
        # Exibe a janela de resultado flutuante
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
