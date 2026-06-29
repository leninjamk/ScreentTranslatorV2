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
        lines = result.get('lines', [])
        if lines:
            return "\n".join([line.get('text', '') for line in lines if line.get('text', '')])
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

def perform_online_ocr(image, api_key=""):
    """
    Executa OCR em uma imagem usando a API do OCR.space com detecção automática de idioma.
    """
    try:
        import io
        import requests
        
        # Converter PIL Image para bytes PNG
        img_buffer = io.BytesIO()
        image.save(img_buffer, format="PNG")
        img_bytes = img_buffer.getvalue()
        
        # Se nenhuma chave for especificada, usar a chave pública de testes 'helloworld'
        key = api_key.strip() if api_key and api_key.strip() else 'helloworld'
        
        url = 'https://api.ocr.space/parse/image'
        files = {'file': ('image.png', img_bytes, 'image/png')}
        payload = {
            'apikey': key,
            'language': 'auto',
            'isOverlayRequired': False,
            'scale': True
        }
        
        response = requests.post(url, files=files, data=payload, timeout=12)
        result = response.json()
        
        if result.get('OCRExitCode') == 1:
            parsed_results = result.get('ParsedResults', [])
            if parsed_results:
                text = parsed_results[0].get('ParsedText', '')
                return text
                
        # Se falhar, retornar a mensagem de erro da API
        err_msg = result.get('ErrorMessage', 'Erro desconhecido da API OCR.space')
        if isinstance(err_msg, list):
            err_msg = ", ".join(err_msg)
        return f"Erro no OCR Online: {err_msg}"
    except Exception as e:
        print(f"Erro no OCR Online: {e}")
        return f"Erro de conexão com OCR Online: {e}"
