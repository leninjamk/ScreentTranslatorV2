import json
import os

CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "shortcut": "Alt+Shift+S",
    "repeat_shortcut": "Ctrl+Alt+S",
    "ocr_lang": "",
    "target_lang": "pt",
    "ocr_engine": "local",
    "ocr_api_key": ""
}

def load_config():
    """
    Carrega as configurações salvas em config.json.
    Se o arquivo não existir, retorna as configurações padrão.
    """
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                # Garantir que todas as chaves padrão existem no dicionário carregado
                for k, v in DEFAULT_CONFIG.items():
                    if k not in config:
                        config[k] = v
                return config
        except Exception as e:
            print(f"Erro ao ler arquivo de configuração: {e}")
            return DEFAULT_CONFIG.copy()
    else:
        return DEFAULT_CONFIG.copy()

def save_config(config):
    """
    Salva o dicionário de configurações em config.json.
    """
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Erro ao salvar arquivo de configuração: {e}")
        return False
