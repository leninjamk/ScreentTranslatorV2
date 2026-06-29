import traceback
import sys

try:
    print("Tentando importar módulos...")
    import PySide6
    print("PySide6 importado com sucesso.")
    import pynput
    print("pynput importado com sucesso.")
    import winocr
    print("winocr importado com sucesso.")
    import deep_translator
    print("deep-translator importado com sucesso.")
    
    print("Importando classes do app...")
    from translator import get_available_ocr_languages
    from ui_components import SettingsWindow, ResultCard
    from main import ScreenTranslatorApp
    
    print("Iniciando ScreenTranslatorApp...")
    app = ScreenTranslatorApp()
    print("App criado. Executando...")
    app.run()
except Exception as e:
    print("CRASH DETECTADO!")
    traceback.print_exc()
    with open("crash_log.txt", "w", encoding="utf-8") as f:
        f.write(traceback.format_exc())
    sys.exit(1)
