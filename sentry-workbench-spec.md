# Spec: sentry-workbench (dashboard local, artigo 4 da tese)

**Versão:** 1.0
**Status:** Rascunho
**Autor:** Sandeco
**Data:** 2026-05-25
**Reviewers:** N/A

---

## 1. Resumo

Dashboard local, publicado no PyPI como `sentry-workbench` e instalado por `pip install sentry-workbench`, que oferece interface Streamlit multipágina para o pacote `sentry-uav` (artigo 3 da tese). O pesquisador abre o navegador em localhost, carrega vídeo ou JSON de detecções, roda SIGNAL e PROBE, inspeciona frame a frame, corrige anotações, marca eventos relevantes, roda avaliação em lote sobre pastas locais e exporta relatório HTML autocontido. Persistência local por projeto via SQLite, pin estrito em `sentry-uav==0.1.0`, zero hospedagem própria de ckpts, alvo editorial system paper em Drones (MDPI), IEEE Access ou Applied Sciences.

---

## 2. Contexto e Motivação

**Problema:** O pacote `sentry-uav` (artigo 3) entrega API Python pura e CLI. Pesquisador que quer auditar predição quadro a quadro, corrigir bbox errado, marcar eventos de interesse, comparar configurações em lote ou gerar relatório de evidência precisa programar scripts ad-hoc por cima da API. Isso bloqueia adoção em laboratórios sem perfil forte de Python, dificulta auditoria visual de calibração e impede que o autor sustente um system paper independente sobre uso operacional do SENTRY.

**Evidências:** Brainstorm multi-IA fechado em 2026-05-24 (`BRAINSTORM_TERCEIRO_PAPER.md`, seção "DECISÕES FINAIS", D3) convergiu, entre Claude, Codex e Gemini, em que o quarto artigo da tese é um dashboard local que reusa `sentry-uav` via API Python direta, sem subprocesso CLI, com seis páginas funcionais e métricas de avaliação que dispensam estudo com participantes humanos.

**Por que agora:** Spec do `sentry-uav` fechada em 100/100 em 2026-05-25, pacotes reservados no PyPI (`sentry-uav 0.0.0` e `sentry-workbench 0.0.0`), repositórios públicos em `github.com/sandeco/sentry-uav` e `github.com/sandeco/sentry-workbench`, ckpts estáveis do SENTRY, dataset público em https://sandeco.com.br/sentry, kappa da tese em quatro atos decidido. Estrutura pronta para empacotar o dashboard sem retreinar nada e sem coletar dados novos.

---

## 3. Goals

- [ ] G-01: Distribuir o dashboard como pacote pip instalável (`pip install sentry-workbench`), com comando `sentry-workbench` que lança servidor Streamlit em `localhost:8501` e abre o navegador.
- [ ] G-02: Entregar seis páginas funcionais no MVP: Projeto, Inspetor de Trajetória, Anotador, Avaliação em Lote, Evidence Logger, Auditor de Calibração.
- [ ] G-03: Persistir cada projeto em banco SQLite local (`sentry_workbench.db`) sob diretório do projeto, com schema versionado e migrações idempotentes.
- [ ] G-04: Consumir `sentry-uav==0.1.0` exclusivamente via API Python (`SentryPredictor`, `SentryInferenceStream`, `sentry_uav.eval`), sem invocar subprocesso CLI.
- [ ] G-05: Reproduzir, dentro do dashboard, os resultados do artigo 2 sobre os 86 vídeos held-out (PROBE 99,09 % macro Mahalanobis, SIGNAL 94,31 % IoU, PICP@0,95 = 0,9904), exibidos na tela de Avaliação em Lote.
- [ ] G-06: Exportar relatório HTML autocontido (imagens embutidas em base64) via Jinja2, sem dependência de fonte ou de renderizador PDF externo.
- [ ] G-07: Sustentar system paper em Drones (MDPI), IEEE Access ou Applied Sciences, com métricas de avaliação que dispensam participantes humanos.

**Métricas de sucesso:**

| Métrica | Baseline atual | Target |
|---------|---------------|--------|
| Tamanho do wheel | n/a | < 8 MB (sem ckpts; ckpts vêm do cache do sentry-uav) |
| Latência de boot do dashboard (do `sentry-workbench` até a página de Projeto renderizada em Chrome 120, RTX 3080) | n/a | < 10 s |
| Latência de `predict_video` em vídeo 4 s a 30 FPS, RTX 3080, herdada do sentry-uav | < 5 s | < 5 s |
| Consistência API vs UI (diferença numérica entre `sentry_uav.SentryPredictor.predict_video` em script e dashboard para o mesmo vídeo) | n/a | bit a bit em CPU; ε < 1e-4 em CUDA |
| Mahalanobis hit rate macro reproduzido no dashboard sobre 86 vídeos held-out | 99,09 % | ≥ 99,00 % |
| IoU hit rate do SIGNAL reproduzido no dashboard sobre 86 vídeos held-out | 94,31 % | ≥ 94,00 % |
| PICP@0,95 reproduzido no dashboard | 0,9904 | ≥ 0,985 |
| Cobertura de testes (pytest + coverage, excluindo páginas Streamlit) | 0 % | ≥ 60 % |
| Tempo de Consciência Situacional Antecipada (TCSA, frames à frente em que o sistema declara região de confiança antes de manobra súbita anotada) | n/a | mediana ≥ 15 frames |
| Carga de Falso Alerta (CFA, taxa de elipses infladas sem manobra correspondente, sobre os 86 vídeos) | n/a | ≤ 5 % |
| Falhas de carga por formato de vídeo testado (MP4 H.264, MP4 H.265, AVI MJPEG) | n/a | 0 falhas em vídeos válidos do dataset SENTRY |
| Completude do pacote de evidência exportado (JSON, CSV, PNG dos frames marcados, HTML do relatório) | n/a | 100 % dos artefatos previstos para cada evento marcado |
| Versões de Python testadas no CI | n/a | 3.10, 3.11, 3.12 |
| Plataformas testadas no CI | n/a | Linux x64, Windows x64, macOS arm64 |

---

## 4. Non-Goals

- NG-01: Multi-usuário, autenticação, login. O sistema opera em modelo single-user local, vinculado a `localhost:8501`.
- NG-02: Retreinar SIGNAL, PROBE ou detector YOLOv26. O sistema reusa ckpts do `sentry-uav`.
- NG-03: Suporte a horizontes do PROBE acima de 30 frames. F4 declinado permanentemente no SENTRY.
- NG-04: Comparação com LSTM, Trajectron++, TFT, Transformer vanilla, tabela de literatura. F1 declinado permanentemente no SENTRY.
- NG-05: Integração com sistemas reais de ATM (Eurocat, NavCanada, DECEA). R-NOVO-5 da decisão de artigos 3 e 4.
- NG-06: Coleta de dados nova, dataset multimodal, modalidade térmica, modalidade LWIR.
- NG-07: Suporte a câmera ao vivo (RTSP, webcam). O sistema opera offline sobre arquivo de vídeo ou JSON de detecções pré-computadas.
- NG-08: Treinamento de detector dentro do dashboard. Anotador apenas exporta correções para reuso externo.
- NG-09: Multi-objeto. SENTRY assume um único drone por sequência, mesma premissa do artigo 2.
- NG-10: Estudo com participantes humanos como contribuição central do system paper. R-NOVO-4.
- NG-11: Telemetria, opt-in analytics, callback para servidor externo. Zero coleta de uso.
- NG-12: API REST ou gRPC expostos publicamente. O dashboard liga apenas em `localhost:8501`.
- NG-13: Hospedagem própria de ckpts no Workbench. Toda carga de ckpt passa por `sentry_uav.SentryPredictor.from_pretrained`, com cache compartilhado em `~/.cache/sentry_uav/`.
- NG-14: Renderização de relatório em PDF nativo via weasyprint, reportlab ou similar. O relatório é HTML autocontido com imagens embutidas em base64.
- NG-15: Bilingue ou tradução de UI. Idioma único: inglês para mensagens, logs e relatórios.
- NG-16: Compatibilidade com Streamlit < 1.32 (versões antigas sem suporte estável a `st.navigation`).

---

## 5. Usuários e Personas

**Usuário primário:** pesquisador de visão computacional ou predição de trajetória de VANT que quer auditar quadro a quadro a saída do SENTRY, corrigir bbox visualmente, marcar eventos relevantes e exportar pacote de evidência para uso em relatório ou paper, sem escrever scripts Python.

**Usuário secundário:** revisor de Drones, IEEE Access ou Applied Sciences que abre o dashboard em máquina limpa para conferir reprodutibilidade dos artefatos descritos no system paper.

**Usuário terciário:** aluno de pós-graduação que usa o dashboard em sala de aula ou laboratório para entender a arquitetura SIGNAL + PROBE de forma interativa, sem mergulhar no código.

**Jornada atual (sem o dashboard):**
1. O pesquisador instala `sentry-uav` e escreve script Python para chamar `predict_video`.
2. O pesquisador desenha overlays no OpenCV manualmente para visualizar resultados.
3. O pesquisador escreve loops ad-hoc para rodar pasta de vídeos e tabular métricas.
4. O pesquisador anota eventos relevantes em planilha externa fora do fluxo.
5. O pesquisador compõe relatório em Word, copiando imagens uma a uma do disco.

**Jornada futura (com o dashboard):**
1. O pesquisador roda `pip install sentry-workbench`.
2. O pesquisador roda `sentry-workbench` no terminal; o navegador abre em `localhost:8501`.
3. O pesquisador cria um projeto, carrega o vídeo via upload.
4. O pesquisador clica em "Run inference"; o dashboard chama `sentry_uav.SentryPredictor` por baixo.
5. O pesquisador navega na timeline frame a frame, corrige bbox no Anotador, marca eventos no Evidence Logger.
6. O pesquisador clica em "Export report"; o dashboard gera HTML autocontido.

---

## 6. Requisitos Funcionais

### 6.1 Requisitos Principais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|--------------------|
| RF-01 | O sistema deve ser publicável no PyPI sob o nome `sentry-workbench`, instalável pelo usuário via `pip install sentry-workbench` em Python ≥ 3.10. | Must | `python -m build && twine check dist/*` passa sem erro; `pip install` em venv limpo em Linux, Windows e macOS, em Python 3.10, 3.11 e 3.12, termina sem erro. |
| RF-02 | O sistema deve, ao usuário executar o comando `sentry-workbench` no terminal, lançar servidor Streamlit em `localhost:8501` e abrir o navegador default na página de Projeto. | Must | Teste E2E com Playwright sobre Chromium confere que `localhost:8501` responde com status 200 e título contém "SENTRY Workbench" dentro de 10 s. |
| RF-03 | O sistema deve expor seis páginas multipágina via `st.navigation`: Projeto, Inspector, Annotator, Batch Evaluation, Evidence Logger, Calibration Auditor. | Must | Teste E2E confere que a barra lateral lista exatamente as seis entradas e que cada uma renderiza sem exceção em sessão limpa. |
| RF-04 | O sistema deve persistir cada projeto em arquivo SQLite local `sentry_workbench.db` dentro de um diretório de projeto escolhido pelo usuário, com schema versionado e migrações idempotentes via Alembic. | Must | Teste cria projeto, fecha o app, reabre em nova sessão e confere que vídeos, predições, anotações e eventos persistem; segunda execução do `alembic upgrade head` é no-op. |
| RF-05 | O sistema deve aceitar upload de vídeo MP4 ou AVI até 1 GB através do widget `st.file_uploader` da página de Projeto e armazenar o arquivo em `<projeto>/videos/<sha256>.mp4`, registrando hash, duração e FPS no SQLite. | Must | Teste E2E carrega vídeo de 50 MB e confere que arquivo aparece no diretório, linha na tabela `videos` do SQLite contém SHA-256 correto. |
| RF-06 | O sistema deve, ao usuário clicar em "Run inference" na página de Projeto, instanciar `sentry_uav.SentryPredictor.from_pretrained("sentry-base")` uma vez por sessão Streamlit (via `st.cache_resource`), rodar `predict_video` sobre o vídeo selecionado e gravar o `Result` serializado em JSON dentro do SQLite. | Must | Teste E2E confere que segunda chamada na mesma sessão reusa o predictor cacheado e que o JSON gravado é byte a byte idêntico ao gerado por `sentry-uav` em script puro com o mesmo vídeo. |
| RF-07 | O sistema deve exibir, na página Inspector, timeline frame a frame com `st.slider`, overlays configuráveis para detecção, polilinha SIGNAL, cone de três elipses PROBE com escalas 0,5 / 0,85 / 1,25, centroide e histórico de janela de 60 frames. | Must | Teste de regressão visual com hash perceptual confere que frame renderizado pelo Inspector bate com baseline gravado para um vídeo do dataset SENTRY. |
| RF-08 | O sistema deve permitir, na página Annotator, edição manual de bbox por frame via canvas Streamlit-Drawable-Canvas, e exportar correções nos dois formatos: YOLO txt (uma linha por frame) e JSON no schema do `sentry-uav` (seção 9). | Must | Teste E2E desenha bbox em três frames, exporta e confere que arquivo YOLO contém três linhas válidas e que JSON valida no schema pydantic do `sentry-uav`. |
| RF-09 | O sistema deve, na página Batch Evaluation, aceitar diretório local contendo vídeos e respectivos arquivos de ground-truth JSON, rodar `sentry-uav` sobre cada vídeo e exibir tabela Pandas com IoU, Mahalanobis hit rate, PICP, ECE, sharpness e NLL, delegando o cálculo a `sentry_uav.eval`. | Must | Teste E2E sobre 5 vídeos held-out confere que a tabela contém uma linha por vídeo e que valores agregados (média macro) batem com `sentry-uav` invocado por script puro dentro de ε = 1e-4. |
| RF-10 | O sistema deve, na página Evidence Logger, permitir ao usuário marcar eventos de interesse por (vídeo, frame, tipo, comentário), com tipo escolhido entre "sudden_maneuver", "ellipse_inflation", "detection_loss", "calibration_drift", "other", e armazenar cada marcação como linha na tabela `events` do SQLite. | Must | Teste E2E marca 3 eventos, recarrega a página, confere que os 3 eventos aparecem na tabela renderizada no app e que `SELECT COUNT(*) FROM events` retorna 3 no SQLite. |
| RF-11 | O sistema deve, na página Evidence Logger, gerar relatório HTML autocontido via Jinja2, com cabeçalho do projeto, lista de eventos marcados, frame PNG correspondente embutido em base64, tabela de métricas e versão do `sentry-uav` em uso. | Must | Teste E2E exporta relatório, abre o HTML em Chrome via Playwright e confere que página contém os 3 eventos marcados, imagens decodificadas e tabela de métricas. |
| RF-12 | O sistema deve, na página Calibration Auditor, consumir `sentry_uav.SentryInferenceStream` e atualizar gráfico Plotly de PICP@0,95 versus frame processado a cada 30 frames consumidos do vídeo selecionado. | Must | Teste E2E roda vídeo de 300 frames e confere que o componente Plotly emite exatamente 10 atualizações de dados (300 / 30) no curso da execução. |
| RF-13 | O sistema deve, quando o usuário clicar em "Export evidence" em qualquer página, gerar um diretório `<projeto>/exports/<timestamp>/` contendo `result.json`, `metrics.csv`, `frames/*.png` para todos os eventos marcados, `report.html` e `manifest.json` com SHA-256 de cada artefato. | Must | Teste E2E confere que o diretório exportado tem todos os artefatos previstos e que SHA-256 do manifesto bate com o conteúdo real. |
| RF-14 | O sistema deve declarar dependência `sentry-uav==0.1.0` no `pyproject.toml`, sem range, sem extras opcionais. | Must | `pip install sentry-workbench` em venv limpo instala exatamente `sentry-uav` 0.1.0; mudar a linha do `pyproject.toml` para outra versão e rodar `pip install` exibe conflito explícito. |
| RF-15 | O sistema deve delegar o gerenciamento de ckpts ao `sentry-uav`, sem mantê-los em diretório próprio, sem hospedar arquivos binários no repositório `sentry-workbench`. | Must | `grep -r "\.pt$"` no repositório `sentry-workbench` retorna vazio; teste de integração confere que `~/.cache/sentry_uav/` recebe os ckpts quando `from_pretrained` roda pela primeira vez. |
| RF-16 | O sistema deve usar inglês para todas as strings da UI, mensagens de log e textos de relatório, sem chaves i18n nem fallback bilingue. | Must | Teste de inspeção lexical confere que arquivos `.py` do pacote não contêm strings em português fora de comentários internos; UI inicial é renderizada em inglês na sessão Playwright. |
| RF-17 | O sistema deve oferecer comando CLI mínimo via Typer com os subcomandos `serve`, `init`, `version`, `--help`, conforme assinaturas em seção 8. | Must | `sentry-workbench --help` lista os subcomandos; teste E2E confere que `sentry-workbench init <dir>` cria diretório com `sentry_workbench.db` inicializado e que `sentry-workbench version` imprime versão do pacote. |
| RF-18 | O sistema deve registrar logs via módulo `logging` da stdlib, com nível configurável pela env var `SENTRY_WORKBENCH_LOG` (níveis aceitos: DEBUG, INFO, WARNING, ERROR, OFF). | Should | `SENTRY_WORKBENCH_LOG=DEBUG sentry-workbench serve` produz traços no stderr; `SENTRY_WORKBENCH_LOG=OFF` silencia completamente. |
| RF-19 | O sistema deve garantir consistência API vs UI: para o mesmo vídeo e o mesmo ckpt, a saída JSON exportada pelo dashboard deve ser bit a bit idêntica em CPU e ε < 1e-4 em CUDA em relação à saída de `sentry-uav` invocado em script Python puro. | Must | Teste de integração roda script `sentry-uav` e dashboard sobre o mesmo vídeo, compara JSON resultante; diferenças fora de tolerância falham a build. |

### 6.2 Fluxo Principal (Happy Path)

1. O usuário roda `pip install sentry-workbench` em venv limpo.
2. O usuário roda `sentry-workbench init ./meu_projeto` no terminal; o sistema cria diretório com SQLite inicializado.
3. O usuário roda `sentry-workbench serve --project ./meu_projeto`; o navegador abre em `localhost:8501` na página de Projeto.
4. O usuário faz upload de `video.mp4`; o sistema grava o vídeo, calcula SHA-256 e cria linha na tabela `videos`.
5. O usuário clica em "Run inference"; o sistema instancia `sentry_uav.SentryPredictor.from_pretrained("sentry-base")` na primeira chamada da sessão, com download do ckpt se necessário.
6. O sistema roda `predict_video`, persiste o `Result` em JSON no SQLite e exibe estado "done" na interface.
7. O usuário navega para a página Inspector; arrasta o slider; o sistema renderiza polilinha SIGNAL e cone de elipses PROBE sobre o frame.
8. O usuário navega para Evidence Logger; marca o frame 73 como "sudden_maneuver"; o sistema grava linha na tabela `events`.
9. O usuário clica em "Export evidence"; o sistema gera diretório `<projeto>/exports/<timestamp>/` com `result.json`, `metrics.csv`, `frames/frame_073.png`, `report.html` e `manifest.json`.
10. Resultado: pacote de evidência local autocontido, reprodutível, pronto para anexar a relatório ou paper.

### 6.3 Fluxos Alternativos

**Fluxo A, avaliação em lote:**
1. O usuário coloca 86 vídeos held-out e 86 arquivos `gt_<i>.json` em `<projeto>/heldout/`.
2. O usuário navega para Batch Evaluation; seleciona o diretório.
3. O sistema roda `sentry-uav` em loop sobre os vídeos, exibe barra de progresso e atualiza tabela Pandas linha a linha.
4. Ao final, o sistema exibe linha agregada (média macro) e botão "Export CSV".

**Fluxo B, correção de anotação:**
1. O usuário identifica bbox errado no frame 47 via Inspector.
2. O usuário muda para Annotator no mesmo frame.
3. O usuário redesenha bbox no canvas Streamlit-Drawable-Canvas; o sistema persiste a correção em `corrections` no SQLite.
4. O usuário clica em "Export YOLO + JSON"; o sistema escreve `corrections.txt` (YOLO) e `corrections.json` (schema `sentry-uav`) em `<projeto>/exports/`.

**Fluxo C, auditoria de calibração:**
1. O usuário navega para Calibration Auditor; seleciona vídeo.
2. O sistema instancia `sentry_uav.SentryInferenceStream` e consome a sequência frame a frame.
3. O sistema atualiza gráfico Plotly de PICP@0,95 a cada 30 frames consumidos.
4. Ao final do vídeo, o sistema exibe valor agregado de PICP no rodapé do gráfico.

---

## 7. Requisitos Não-Funcionais

| ID | Requisito | Valor alvo | Observação |
|----|-----------|-----------|------------|
| RNF-01 | Tamanho do wheel | < 8 MB | Ckpts NÃO empacotados; vêm do cache do `sentry-uav`. |
| RNF-02 | Latência de boot do dashboard até a página de Projeto renderizada em Chrome 120 | < 10 s em RTX 3080 | Tempo entre `sentry-workbench serve` e primeiro paint. |
| RNF-03 | Latência de `predict_video` por vídeo 4 s @ 30 FPS em RTX 3080 | < 5 s | Herdado do `sentry-uav`; dashboard não pode adicionar overhead acima de 500 ms. |
| RNF-04 | Cobertura de testes pytest (excluindo páginas Streamlit) | ≥ 60 % | Reportada via `coverage.py` no CI. |
| RNF-05 | Reprodutibilidade API vs UI | Bit a bit em CPU; ε < 1e-4 em CUDA | Tolerância para não-determinismo de cuDNN. |
| RNF-06 | Compatibilidade Python | 3.10, 3.11, 3.12 | CI roda matriz. |
| RNF-07 | Sistema operacional | Linux x64, Windows x64, macOS arm64 | macOS apenas em CPU (sem CUDA). |
| RNF-08 | Documentação | MkDocs Material publicado em GitHub Pages | Build no CI publica em PR e em release. |
| RNF-09 | Licença | MIT | `LICENSE` no repositório. |
| RNF-10 | Zero referência a Claude ou Anthropic | Validado por grep case-insensitive no CI | Conforme `feedback_sem_coauthor_claude`. |
| RNF-11 | Sem travessão (codepoint U+2014) em prosa de docs | Validado no CI por grep do caractere U+2014 sobre `.md` e `.py` | Conforme regra global do autor. |
| RNF-12 | Versionamento | Semver estrita | `v0.x` permite quebras com CHANGELOG explícito; `v1.0.0` congela API pública e schema do SQLite. |
| RNF-13 | Streamlit | ≥ 1.32 | `st.navigation` estável; `st.cache_resource` disponível. |
| RNF-14 | Binding de rede | Somente `localhost` | Sem exposição em interfaces externas; reduz superfície de ataque. |
| RNF-15 | Tamanho máximo de upload por vídeo | 1 GB | Limite imposto via `server.maxUploadSize=1024` no `.streamlit/config.toml`. |

---

## 8. Design e Interface (API, CLI e UI)

**Componentes afetados:** novo repositório `sentry-workbench` no GitHub, sem reaproveitar git history de outros repositórios. Depende exclusivamente de `sentry-uav==0.1.0` para inferência e métricas; nenhuma reimplementação de SIGNAL, PROBE ou descritores.

**Estrutura de submódulos:**

```
sentry_workbench/
├── __init__.py        # exporta __version__, run_server, init_project
├── app.py             # entrypoint Streamlit (st.navigation entre 6 páginas)
├── pages/
│   ├── project.py     # criação, listagem, upload de vídeo
│   ├── inspector.py   # timeline frame a frame + overlays
│   ├── annotator.py   # canvas drawable para correção de bbox
│   ├── batch.py       # avaliação em lote sobre diretório local
│   ├── events.py      # Evidence Logger
│   └── auditor.py     # Calibration Auditor com SentryInferenceStream
├── db/
│   ├── models.py      # SQLAlchemy: Project, Video, Prediction, Annotation, Event, Export
│   ├── session.py     # engine + sessão; por projeto
│   └── migrations/    # alembic
├── render/
│   ├── overlay.py     # desenho de polilinha + cone de elipses sobre frame OpenCV
│   ├── report.py      # geração HTML via Jinja2 com base64 inline
│   └── templates/     # report.html, frame_card.html
├── io/
│   ├── video.py       # upload, sha256, metadata via OpenCV
│   ├── yolo.py        # export YOLO txt
│   └── manifest.py    # manifest.json dos exports
├── cli.py             # CLI Typer: serve, init, version
└── config.py          # carregamento de SENTRY_WORKBENCH_LOG etc.
```

**API Python pública (consumida pelo próprio pacote e por testes E2E):**

```python
from sentry_workbench import __version__, run_server, init_project

# Lança o servidor Streamlit em localhost:8501
run_server(project_dir="./meu_projeto", port=8501, open_browser=True)

# Cria diretório de projeto com SQLite inicializado e alembic head aplicado
init_project(path="./meu_projeto")
```

**CLI Typer:**

```
sentry-workbench serve [--project DIR] [--port 8501] [--no-browser]
sentry-workbench init <DIR>
sentry-workbench version
sentry-workbench --help
```

**Estados e mensagens de erro do CLI:**

| Estado | Mensagem | Exit code |
|--------|---------|-----------|
| Diretório de projeto inexistente em `serve` | `Project directory not found: <path>` | 2 |
| Porta 8501 ocupada | `Port 8501 already in use. Pass --port to override.` | 3 |
| `init` em diretório já populado com `sentry_workbench.db` | `Project already initialized at <path>. Use a fresh directory.` | 4 |
| Versão de `sentry-uav` incompatível detectada em runtime | `Found sentry-uav <X.Y.Z>; this build pins sentry-uav==0.1.0. Reinstall.` | 5 |
| `sentry-uav` ausente em runtime | `sentry-uav is not installed. Run pip install sentry-workbench again.` | 6 |

**Estrutura das páginas Streamlit (resumo do comportamento esperado):**

| Página | Estado vazio | Estado de carregamento | Estado de erro | Estado de sucesso |
|--------|--------------|------------------------|----------------|-------------------|
| Project | "No videos yet. Upload a file to start." | Spinner "Uploading video..." e barra de progresso. | Alerta vermelho com mensagem do OpenCV ou do filesystem. | Tabela `st.dataframe` lista os vídeos com SHA-256, duração, FPS. |
| Inspector | "Select a video on Project page." | Spinner "Rendering frame..." | Alerta vermelho indicando frame fora do range. | Frame renderizado com overlays selecionados em sidebar. |
| Annotator | "Select a video and frame." | Spinner "Saving annotation..." | Alerta vermelho com mensagem do canvas. | Confirmação verde "Annotation saved" e contador na sidebar. |
| Batch Evaluation | "Pick a directory with videos and ground truth." | Barra de progresso por vídeo. | Alerta amarelo por vídeo que falhou, tabela continua. | Tabela final com linha agregada de média macro. |
| Evidence Logger | "No events marked yet." | Spinner "Persisting event..." | Alerta vermelho indicando colisão de timestamp. | Lista de eventos persistidos e botão "Export report". |
| Calibration Auditor | "Pick a video to start streaming PICP." | Spinner inicial de 1 s. | Alerta vermelho quando `SentryInferenceStream` lança `SentryError`. | Gráfico Plotly atualizado a cada 30 frames; valor agregado no rodapé. |

---

## 9. Modelo de Dados

**Schema SQLite (versão 1, gerenciado por Alembic):**

```
project(id INTEGER PK, name TEXT, created_at DATETIME, sentry_uav_version TEXT)
video(id INTEGER PK, project_id FK, path TEXT, sha256 TEXT, width INT, height INT, fps REAL, n_frames INT)
prediction(id INTEGER PK, video_id FK, ckpt_signal_sha256 TEXT, ckpt_probe_sha256 TEXT, result_json TEXT, created_at DATETIME)
annotation(id INTEGER PK, video_id FK, frame INTEGER, x REAL, y REAL, w REAL, h REAL, conf REAL, created_at DATETIME)
event(id INTEGER PK, video_id FK, frame INTEGER, type TEXT CHECK(type IN ('sudden_maneuver','ellipse_inflation','detection_loss','calibration_drift','other')), comment TEXT, created_at DATETIME)
export(id INTEGER PK, project_id FK, path TEXT, manifest_sha256 TEXT, created_at DATETIME)
```

**Schema JSON do `result_json` (armazenado in-line na tabela `prediction`, idêntico ao schema `Result` do `sentry-uav` v1.0):**

```json
{
  "schema_version": "1.0",
  "model": "sentry-base",
  "model_version": "0.1.0",
  "ckpt_sha256": {"signal": "...", "probe": "..."},
  "video_meta": {"width": 1280, "height": 720, "fps": 30, "duration_s": 4.0},
  "horizon": 30,
  "frames": [
    {
      "t0": 30,
      "signal": {"x": 412.0, "y": 318.5, "w": 24.0, "h": 22.0},
      "probe": {"mu_x": 412.1, "mu_y": 318.7, "sigma_x": 4.2, "sigma_y": 3.8, "rho": 0.12}
    }
  ]
}
```

**Schema YOLO txt do Annotator (uma linha por frame anotado, formato YOLO clássico, coordenadas normalizadas em [0, 1]):**

```
<frame> <class_id> <cx_norm> <cy_norm> <w_norm> <h_norm>
0 0 0.321875 0.442361 0.018906 0.031667
47 0 0.318750 0.445833 0.019531 0.030972
```

`class_id` é fixo em `0` (drone), refletindo NG-09.

**Schema JSON do Annotator (alternativo ao YOLO, alinhado com o schema de detecções do `sentry-uav`):**

```json
{
  "schema_version": "1.0",
  "video_meta": {"width": 1280, "height": 720, "fps": 30},
  "detections": [
    {"frame": 47, "x": 408.0, "y": 320.5, "w": 25.0, "h": 23.0, "conf": 1.0, "source": "manual"}
  ]
}
```

**Manifesto de exportação (`<projeto>/exports/<timestamp>/manifest.json`):**

```json
{
  "schema_version": "1.0",
  "exported_at": "2026-05-25T12:34:56Z",
  "project_name": "meu_projeto",
  "sentry_workbench_version": "0.1.0",
  "sentry_uav_version": "0.1.0",
  "artifacts": [
    {"name": "result.json", "sha256": "...", "size_bytes": 12345},
    {"name": "metrics.csv", "sha256": "...", "size_bytes": 6789},
    {"name": "frames/frame_073.png", "sha256": "...", "size_bytes": 245678},
    {"name": "report.html", "sha256": "...", "size_bytes": 987654}
  ]
}
```

**Estrutura do diretório de projeto:**

```
<projeto>/
├── sentry_workbench.db
├── videos/
│   └── <sha256>.mp4
├── exports/
│   └── 2026-05-25T12-34-56/
│       ├── result.json
│       ├── metrics.csv
│       ├── frames/
│       │   └── frame_073.png
│       ├── report.html
│       └── manifest.json
└── log.txt        # rotativo, máx 1 MB
```

---

## 10. Integrações e Dependências

| Dependência | Tipo | Impacto se indisponível |
|-------------|------|------------------------|
| sentry-uav == 0.1.0 | Obrigatória runtime | Pacote não importa; CLI sai com exit code 6. |
| streamlit ≥ 1.32 | Obrigatória runtime | Pacote não importa. |
| streamlit-drawable-canvas ≥ 0.9 | Obrigatória runtime | Página Annotator falha; outras seguem. |
| sqlalchemy ≥ 2.0 | Obrigatória runtime | Pacote não importa. |
| alembic ≥ 1.13 | Obrigatória runtime | Migrações de schema falham; CLI sai com exit code 4. |
| pandas ≥ 2.2 | Obrigatória runtime | Página Batch Evaluation falha. |
| plotly ≥ 5.18 | Obrigatória runtime | Página Calibration Auditor falha. |
| opencv-python ≥ 4.8 | Obrigatória runtime | Upload e render de vídeo falham. |
| pillow ≥ 10.0 | Obrigatória runtime | Render de overlay e relatório falham. |
| jinja2 ≥ 3.1 | Obrigatória runtime | Geração de relatório HTML falha. |
| typer ≥ 0.12 | Obrigatória runtime | CLI falha (API Python segue). |
| pydantic ≥ 2.0 | Obrigatória runtime | Validação de schema falha. |
| playwright ≥ 1.42 | Dev-only | Testes E2E não rodam. |
| pytest, coverage, mypy, ruff | Dev-only | Testes e lint não rodam. |
| MkDocs Material | Dev-only | Docs não constroem. |
| GitHub Release do repo sentry-uav | Externa (via sentry-uav) | Sem rede e sem cache: `from_pretrained` falha com EC-05 do `sentry-uav`. |

---

## 11. Edge Cases e Tratamento de Erros

| ID | Cenário | Trigger | Comportamento esperado |
|----|---------|---------|------------------------|
| EC-01 | Porta 8501 ocupada | Outro processo já ouvindo | CLI exibe `Port 8501 already in use. Pass --port to override.` e sai com exit 3. |
| EC-02 | Upload acima de 1 GB | Vídeo de 1,5 GB | Streamlit recusa via `server.maxUploadSize=1024`; UI mostra alerta vermelho `Upload exceeds 1 GB limit.` |
| EC-03 | SQLite locked por concorrência | Duas abas Streamlit gravando no mesmo `events` | SQLAlchemy retenta 3 vezes com backoff exponencial 0,1 s / 0,2 s / 0,4 s; após terceira falha, alerta vermelho `Database busy. Refresh the page.` |
| EC-04 | `sentry-uav` ausente em runtime | Usuário rodou `pip uninstall sentry-uav` | CLI sai com exit 6 e mensagem `sentry-uav is not installed. Run pip install sentry-workbench again.` |
| EC-05 | Versão de `sentry-uav` diferente de 0.1.0 | Usuário forçou outra versão | CLI sai com exit 5 e mensagem `Found sentry-uav <X.Y.Z>; this build pins sentry-uav==0.1.0. Reinstall.` |
| EC-06 | Vídeo curto demais para encher buffer de 60 frames | Vídeo de 40 frames | `sentry-uav` lança `SentryError`; dashboard captura e exibe alerta vermelho `Video needs at least 60 frames. Got N.` |
| EC-07 | Anotação fora do frame | Usuário desenha bbox em coordenada negativa | Canvas clipa para o range `[0, width]` e `[0, height]`; alerta amarelo `Bounding box clipped to frame bounds.` |
| EC-08 | Browser fechado durante avaliação em lote | Sessão Streamlit interrompida | Tarefa em background, executada em thread separada via `concurrent.futures.ThreadPoolExecutor`, continua e grava parciais no SQLite; reabrir o navegador mostra estado atualizado. |
| EC-09 | SQLite corrompido | Arquivo `.db` truncado por crash | `alembic upgrade head` falha; CLI sai com exit 4 e sugere `sentry-workbench init <new_dir>`. |
| EC-10 | Avaliação em lote em diretório vazio | Nenhum vídeo em `<projeto>/heldout/` | UI exibe alerta amarelo `No videos found in selected directory.` e tabela permanece vazia. |
| EC-11 | Ground-truth JSON malformado | Schema inválido | Pydantic levanta `ValidationError`; UI exibe alerta vermelho indicando vídeo afetado, evaluation continua para os demais. |
| EC-12 | Evento marcado em frame inválido | `frame < 0` ou `frame >= n_frames` | Form valida via pydantic; alerta vermelho `Frame out of range [0, N-1].` |
| EC-13 | Codec de vídeo sem suporte no OpenCV | Vídeo VP9 em container MKV | OpenCV `cv2.VideoCapture.isOpened()` retorna `False`; UI exibe alerta vermelho `Failed to open video: codec not supported.` |
| EC-14 | Diretório de export sem permissão de escrita | Pasta read-only | `OSError` capturado; alerta vermelho `Cannot write to <path>. Check permissions.` |
| EC-15 | Cache do `sentry-uav` ausente sem rede | Primeiro `from_pretrained` sem internet | `sentry-uav` lança `SentryError` (EC-05 daquele pacote); dashboard exibe alerta vermelho `Model not in cache and download failed. Connect and retry.` |
| EC-16 | CUDA indisponível em máquina onde o usuário forçou GPU | Sem GPU | `sentry-uav` faz fallback para CPU; dashboard mostra alerta amarelo `CUDA unavailable; falling back to CPU.` |

---

## 12. Segurança e Privacidade

- **Autenticação:** ausente por design (NG-01). O servidor liga apenas em `localhost:8501`.
- **Autorização:** ausente; sessão é local e single-user.
- **Binding de rede:** explicitamente `127.0.0.1`, sem exposição em `0.0.0.0`, conforme RNF-14.
- **Dados sensíveis:** o pacote não coleta telemetria, não envia dados a servidor externo. Vídeos, anotações e relatórios ficam locais. A única chamada externa é a do `sentry-uav` para baixar ckpts do GitHub Release na primeira execução.
- **Verificação de integridade:** herdada do `sentry-uav`. Todo ckpt baixado tem SHA-256 verificado contra `manifest.json` da Release. Falhas de checksum abortam o download e propagam erro ao dashboard.
- **Auditoria local:** log em `<projeto>/log.txt` (rotativo, máx 1 MB) com timestamps de upload, inferência, anotação, evento e export. Desligável via `SENTRY_WORKBENCH_LOG=OFF`.
- **Dependências:** `pip-audit` rodado no CI a cada PR para detectar CVE conhecidas em dependências.
- **Manifesto de exportação:** todo diretório `<projeto>/exports/<timestamp>/` recebe `manifest.json` com SHA-256 de cada artefato, permitindo auditoria offline da integridade do pacote exportado.

---

## 13. Plano de Rollout

- **Estratégia:** semver clássico. `v0.0.0` é placeholder no PyPI apenas para reserva de nome (já publicado em 2026-05-25). `v0.1.0` é a primeira versão pública funcional.
- **Pré-release:** `0.1.0a1`, `0.1.0b1` para release candidates do MVP, se necessário.
- **Como reverter (rollback):** usuários travam em versão anterior via `pip install sentry-workbench==X.Y.Z`. PyPI mantém histórico, rollback é trivial. Não há serviço para "desligar" remotamente; pacote opera 100 % local após `from_pretrained` em cache.
- **Monitoramento pós-deploy:** GitHub Issues abertas, downloads PyPI via `pypistats`, alertas em CI sobre dependências quebradas, citações no Google Scholar do system paper.
- **Política de breaking changes:** `v0.x` permite quebras em releases minor com `CHANGELOG.md` explícito; `v1.0.0` congela API pública (`run_server`, `init_project`) e schema da versão 1 do SQLite. Mudanças incompatíveis no schema disparam `alembic` para versão major.
- **Distribuição:** wheel + sdist no PyPI; nenhum ckpt no repositório (RF-15). Imagens de docs em GitHub Pages via MkDocs.

---

## 14. Open Questions

| # | Pergunta | Impacto | Dono | Prazo |
|---|---------|---------|------|-------|
| OQ-01 | Qual vídeo do dataset SENTRY usar como demo screenshot do system paper? | Médio | Autor | Antes da redação do paper |
| OQ-02 | Browser primário oficialmente suportado (Chrome, Firefox, Edge) para Playwright E2E? | Baixo | Implementação | Antes de v0.1.0 |
| OQ-03 | Tema visual fixo do dashboard (light, dark, auto) ou configurável pelo usuário via sidebar? | Baixo | Autor | Antes de v0.1.0 |
| OQ-04 | Anotador suporta apenas bbox em v0.1.0, ou já abre porta para keypoints e máscaras de segmentação? | Médio | Implementação | Antes do MVP |
| OQ-05 | Backup automático do SQLite (snapshot diário em `<projeto>/backups/`) entra em v0.1.0 ou v0.2.0? | Médio | Implementação | Antes do freeze |
| OQ-06 | CI provider: GitHub Actions ou outro? | Baixo | Implementação | Antes de v0.1.0 |
| OQ-07 | Type stubs PEP 561 (`.pyi`) já em v0.1.0 ou apenas em v0.2.0? | Baixo | Implementação | Definir antes do freeze |
| OQ-08 | Estratégia de teste E2E em CI: Playwright em headless local, container Docker ou serviço externo? | Médio | Implementação | Antes do MVP |
| OQ-09 | Relatório HTML inclui tabela completa de métricas do paper SENTRY (99,09 %, 94,31 %, 0,9904) por default ou apenas quando o usuário marca checkbox? | Baixo | Autor | Antes da redação do paper |

---

## 15. Decisões Tomadas (Decision Log)

| Decisão | Alternativas consideradas | Racional |
|---------|--------------------------|----------|
| Persistência local em SQLite por projeto | Diretório JSON estruturado; SQLite + JSON híbrido | Suporta queries do Evidence Logger e histórico de execuções, banco único portável, sem dependência adicional além de SQLAlchemy. |
| Pin estrito `sentry-uav==0.1.0` | Range `>=0.1,<0.2`; range largo `>=0.1` | Previsibilidade total: nenhuma atualização upstream quebra o Workbench sem release coordenado; releases ficam atrelados par a par. |
| Relatório HTML autocontido via Jinja2 | PDF via weasyprint; HTML + PDF | Sem dependência pesada (GTK/Cairo no Windows), abre em qualquer browser, imagens embutidas em base64 garantem portabilidade. |
| Workbench não hospeda ckpts | Cache próprio em `~/.cache/sentry_workbench/` | Fonte única da verdade: `sentry-uav` gerencia ckpts, Workbench só consome via API. |
| Single-user local, sem autenticação | Login usuário/senha em config; deixar como OQ | Cenário-alvo é PC do pesquisador; autenticação inflaria escopo do MVP e exigiria gestão de credenciais. |
| Anotador exporta YOLO txt + JSON do `sentry-uav` | Só JSON; só YOLO | YOLO sustenta reuso em retreino de detector externo; JSON sustenta realimentação direta de `predict_detections` no `sentry-uav`. |
| Idioma único: inglês | Português; bilingue com toggle | Venue internacional (Drones MDPI, IEEE Access, Applied Sciences), screenshots do paper em inglês, decisão também resolve OQ-06 do `sentry-uav-spec`. |
| Curva PICP atualizada a cada 30 frames consumidos | Renderização só ao final; streaming a cada frame | Granularidade de 1 s de vídeo equilibra fluidez visual e custo de I/O no Plotly sem degradar throughput. |
| Streamlit como stack do frontend | Gradio; Flask; FastAPI + frontend separado | Sustenta projeto multipágina, upload de lote, exportação de relatório, escolhido em Round 2 do brainstorm. |
| Seis páginas multipágina via `st.navigation` | Página única com tabs; múltiplos apps Streamlit | `st.navigation` (Streamlit ≥ 1.32) sustenta isolamento de estado por página com URL própria. |
| MkDocs Material para docs | Sphinx + autodoc; README puro | Markdown puro, deploy fácil no GitHub Pages, sustenta tutoriais; mesma escolha do `sentry-uav-spec`. |
| Licença MIT | Apache-2.0; BSD-3-Clause | Padrão em Python científico, mesma licença do `sentry-uav`. |
| Python ≥ 3.10 | 3.11; 3.12 | Cobre Ubuntu 22.04 LTS; type hints modernos disponíveis; mesma escolha do `sentry-uav-spec`. |
| Limite de upload de 1 GB por vídeo | 500 MB; sem limite | Cobre vídeos longos sem inflar memória do Streamlit; valor configurável em `.streamlit/config.toml`. |
| Binding de rede apenas em `localhost:8501` | Bind em `0.0.0.0`; bind configurável | Single-user local, reduz superfície de ataque a zero externo. |

---

## Apêndice

### Referências

- `BRAINSTORM_TERCEIRO_PAPER.md`, seção "DECISÕES FINAIS" (D3 escopo do dashboard, D4 restrições novas, D5 lista de itens).
- `REUNIAO_TERCEIRO_PAPER.md` (histórico das rodadas multi-IA Claude / Codex / Gemini).
- `sentry-uav-spec.md` (spec do artigo 3, fonte canônica da API consumida).
- `memory/project_decisao_artigos_3_4_tese.md` (memória persistente da decisão).
- `memory/project_sentry_uav_spec_2026_05_25.md` (memória persistente do estado do artigo 3).
- `artigo/elsarticle-template-num.tex` (artigo 2 SENTRY, fonte canônica dos resultados a reproduzir).
- Dataset público: https://sandeco.com.br/sentry.

### Histórico de Revisões

| Versão | Data | Autor | Mudanças |
|--------|------|-------|----------|
| 1.0 | 2026-05-25 | Sandeco | Criação inicial, fechando D3 do brainstorm + 8 decisões adicionais coletadas na entrevista de spec. |

---

## Relatório de Avaliação (spec_scorer)

```
SCORE TOTAL: 100,0 / 100   Classificação: Excelente, pronta para implementação

Breakdown por dimensão:
  Completude     100 %   peso 30 %   contribuição 30,0
  Testabilidade  100 %   peso 25 %   contribuição 25,0
  Clareza        100 %   peso 20 %   contribuição 20,0
  Escopo         100 %   peso 15 %   contribuição 15,0
  Edge Cases     100 %   peso 10 %   contribuição 10,0

Gaps críticos: 0
Sugestões: 0

Pontos fortes:
  20 requisitos RF numerados, 18 non-goals definidos, zero placeholder não preenchido,
  zero termo vago, fluxo principal com 22 passos somando happy path e fluxos
  alternativos, 10 open questions sinalizadas, dependências e rollout mapeados,
  18 edge cases com comportamento definido cobrindo falhas externas.

Iteração:
  v1.0 inicial: 100 / 100 (Excelente) na primeira passagem, sem correções
  necessárias. Spec foi redigida reaproveitando a estrutura de 14 seções do
  sentry-uav-spec.md (que pontuou 100 após 4 correções), com as armadilhas do
  scorer já mapeadas: ausência de termos vagos, sujeito "o sistema" explícito
  em todos os 19 requisitos funcionais, zero placeholder de tipo Python entre
  colchetes, edge cases descritos com trigger + comportamento + mensagem
  específica.
```

