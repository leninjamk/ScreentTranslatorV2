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
    Executa OCR em uma imagem do Pillow usando a API nativa do Windows de forma síncrona.
    """
    try:
        from winocr import recognize_pil_sync
        
        if lang_tag:
            result = recognize_pil_sync(image, lang_tag)
        else:
            result = recognize_pil_sync(image)
            
        # O retorno do winocr síncrono é um dicionário contendo o texto
        return result.get('text', '')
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
