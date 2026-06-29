import asyncio
import winocr
from deep_translator import GoogleTranslator

def get_available_ocr_languages():
    """
    Retorna uma lista de tuplas (display_name, language_tag) dos idiomas de OCR
    instalados nativamente no Windows do usuário.
    """
    try:
        from winrt.windows.media.ocr import OcrEngine
        langs = OcrEngine.available_recognizer_languages
        result = []
        for l in langs:
            result.append((l.display_name, l.language_tag))
        if not result:
            result = [("Idioma Padrão do Sistema", "")]
        return result
    except Exception as e:
        print(f"Erro ao obter idiomas do OCR: {e}")
        return [("Idioma Padrão do Sistema", "")]

def perform_ocr(image, lang_tag=None):
    """
    Executa OCR em uma imagem do Pillow usando a API nativa do Windows (winocr).
    Se lang_tag for especificado (ex: 'en-US' ou 'en'), inicializa o OCR com esse idioma.
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # Se lang_tag estiver vazio ou nulo, winocr usa o padrão do perfil do usuário
        if lang_tag:
            # winocr.recognize_pil aceita a linguagem como segundo parâmetro opcional
            result = loop.run_until_complete(winocr.recognize_pil(image, lang_tag))
        else:
            result = loop.run_until_complete(winocr.recognize_pil(image))
            
        loop.close()
        return result.text
    except Exception as e:
        print(f"Erro no OCR: {e}")
        import traceback
        traceback.print_exc()
        return f"Erro no OCR: {e}"

def translate_text(text, target_lang='pt'):
    """
    Traduz o texto usando deep-translator (Google Translate).
    """
    if not text or not text.strip():
        return ""
    try:
        translated = GoogleTranslator(source='auto', target=target_lang).translate(text)
        return translated
    except Exception as e:
        print(f"Erro na tradução: {e}")
        return f"Erro na tradução: {e}"
