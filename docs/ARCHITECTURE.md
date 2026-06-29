# Arquitetura e Estrutura do Projeto (ScreenTranslatorV2)

Este documento detalha o estado atual do projeto, sua estrutura de arquivos, escolhas técnicas, o que deu certo, o que deu errado e as pendências mapeadas.

---

## 1. Estrutura de Arquivos Atual

- [main.py](file:///c:/Users/AnonymousBR/Desktop/Projetos%20Python/ScreentTranslatorV2/main.py): Ponto de entrada da aplicação, gerenciador do atalho de teclado global (`pynput`), do ícone da bandeja do sistema (`QSystemTrayIcon`) e controle central dos fluxos.
- [capture.py](file:///c:/Users/AnonymousBR/Desktop/Projetos%20Python/ScreentTranslatorV2/capture.py): Camada de sobreposição semitransparente em tela cheia para seleção de área por clique e arraste do mouse. Retorna a imagem cortada e a geometria selecionada.
- [translator.py](file:///c:/Users/AnonymousBR/Desktop/Projetos%20Python/ScreentTranslatorV2/translator.py): Integração com o OCR nativo do Windows (`winocr` / `Windows.Media.Ocr`) e com o serviço de tradução gratuito do Google (`deep-translator`).
- [ui_components.py](file:///c:/Users/AnonymousBR/Desktop/Projetos%20Python/ScreentTranslatorV2/ui_components.py): Contém os elementos gráficos da interface:
  - `ResultCard`: Camada flutuante e sem bordas que cobre **exatamente** o local selecionado na tela com o texto traduzido.
  - `SettingsWindow`: Painel clássico de configurações dividido em abas (General, Recognition, Translation, Representation, Diagnostics).
- [debug_run.py](file:///c:/Users/AnonymousBR/Desktop/Projetos%20Python/ScreentTranslatorV2/debug_run.py): Script de inicialização unbuffered utilizado para capturar exceções brutas de inicialização.

---

## 2. O que Funciona Atualmente (Sucessos)

1. **Atalho de Teclado Personalizável**: Registrado via `pynput`, atualiza dinamicamente nas configurações sem precisar reiniciar a aplicação.
2. **OCR Nativo em Alta Velocidade**: Usa o motor nativo do Windows 10/11, eliminando a dependência do Tesseract-OCR externo e funcionando 100% offline.
3. **Tradução por Sobreposição**: A janela de resultado (`ResultCard`) se posiciona perfeitamente sobre a coordenada original do texto capturado, dando o efeito visual de substituição do texto na tela.
4. **Moldura Oficial nas Configurações**: Utiliza a moldura padrão do SO, evitando problemas comuns de renderização que tornavam a janela invisível em determinados drivers de vídeo.
5. **Sistema de Logs**: A aba de diagnóstico (`Diagnostics & Logs`) registra em tempo real os passos do fluxo de OCR e Tradução.

---

## 3. O que Deu Errado & Como Foi Corrigido

- **Erro de Permissão ao Compilar (WinError 5)**: O executável compilado anteriormente continuava ativo em segundo plano.
  * *Solução*: Implementação de um comando para finalizar instâncias pendentes antes da compilação.
- **Janela de Configurações Invisível**: A janela de configurações frameless com transparência do Qt falhava em aparecer devido a restrições de driver de vídeo.
  * *Solução*: Mudança para janelas com molduras oficiais do sistema operacional.

---

## 4. Próximos Passos & Pendências Mapeadas

- [ ] **Configuração da Tecla de Repetição (Ctrl + Alt + S)**: Implementar a lógica que armazena a última coordenada de seleção na tela e executa nova captura/tradução instantânea nessa área.
- [ ] **Gerenciamento de Erros de Rede**: Adicionar fallback para a tradução caso o Google Translate fique indisponível temporariamente.
- [ ] **Persistência de Dados**: Salvar as configurações definidas na janela (como o atalho de teclado e idiomas selecionados) em um arquivo de arquivo de configuração local JSON para persistir após reiniciar o app.
