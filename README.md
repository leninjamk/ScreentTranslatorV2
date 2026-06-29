# ScreenTranslatorV2

Um tradutor de tela moderno e com cantos arredondados, projetado para capturar regiões da tela do computador, ler o texto nativamente com o Windows OCR e traduzir instantaneamente, exibindo a tradução flutuando no mesmo local da captura original.

## Estrutura e Desenvolvimento

As diretrizes do projeto e a arquitetura detalhada estão documentadas nos seguintes arquivos:
- **Instruções Gerais de Desenvolvimento**: [.agents/AGENTS.md](file:///c:/Users/AnonymousBR/Desktop/Projetos%20Python/ScreentTranslatorV2/.agents/AGENTS.md)
- **Estrutura, Estado do Projeto e Pendências**: [docs/ARCHITECTURE.md](file:///c:/Users/AnonymousBR/Desktop/Projetos%20Python/ScreentTranslatorV2/docs/ARCHITECTURE.md)

## Como Executar

### Em modo de desenvolvimento
```bash
python main.py
```

### Como compilar para executável (.exe)
```bash
pyinstaller --onefile --noconsole --name="ScreenTranslator" --collect-all winocr --collect-all pynput main.py
```
O executável compilado estará localizado na pasta `dist/ScreenTranslator.exe`.
