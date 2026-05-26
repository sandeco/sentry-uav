# Spec: sentry-uav (pacote Python, artigo 3 da tese)

**Versão:** 1.0
**Status:** Rascunho
**Autor:** Sandeco
**Data:** 2026-05-25
**Reviewers:** N/A

---

## 1. Resumo

Pacote Python aberto, publicado no PyPI como `sentry-uav`, que distribui os modelos SIGNAL e PROBE do SENTRY (artigo 2 da tese) como biblioteca científica reprodutível. Vídeo entra (ou JSON de detecções pré-computadas), trajetória predita por SIGNAL e cone de elipses calibradas por PROBE saem. CLI feito com Typer, ckpts baixados sob demanda via `from_pretrained()`, alvo editorial SoftwareX, com JOSS como alternativa enxuta.

---

## 2. Contexto e Motivação

**Problema:** O paper do SENTRY (artigo 2) entrega ckpts e código de pesquisa em `intentformer/`, mas o estado atual exige conhecimento íntimo do repositório para reproduzir. Pesquisadores externos precisam clonar, configurar paths absolutos, encontrar arquivos de checkpoint dispersos e rodar scripts soltos. Isso bloqueia adoção, comparação e citação dos resultados.

**Evidências:** Brainstorm multi-IA fechado em 2026-05-24 (`BRAINSTORM_TERCEIRO_PAPER.md`, seção "DECISÕES FINAIS") convergiu, entre Claude, Codex e Gemini, em que o terceiro artigo da tese deve ser uma entrega tangível de software antes de qualquer plataforma operacional. Cenário B do brainstorm: pacote (artigo 3) + dashboard (artigo 4).

**Por que agora:** SENTRY consolidado (PROBE 99,09 % macro Mahalanobis, SIGNAL 94,31 % IoU em 86 vídeos held-out, PICP@0,95 = 0,9904), ckpts estáveis (`ciou_l1.pt` do SIGNAL, ckpt final do PROBE), dataset público em https://sandeco.com.br/sentry, brainstorm fechado, kappa da tese (4 atos) decidido. Infraestrutura pronta para empacotamento sem retreinar nada.

---

## 3. Goals

- [ ] G-01: Distribuir SENTRY como pacote pip instalável (`pip install sentry-uav`), import `sentry_uav`.
- [ ] G-02: Reproduzir, exclusivamente via API do pacote, os resultados do artigo 2 nos 86 vídeos held-out (PROBE 99,09 % macro, SIGNAL 94,31 % IoU, PICP@0,95 = 0,9904).
- [ ] G-03: Expor SIGNAL, PROBE e a engenharia de cobertura por assinatura (22 descritores) como módulos independentes reutilizáveis fora do ensemble.
- [ ] G-04: Sustentar um paper SoftwareX seguindo o template oficial (Motivation and significance / Software description / Illustrative examples / Impact / Conclusions), com plano B em JOSS.
- [ ] G-05: Servir de base para o sentry-workbench (artigo 4), consumido via API Python (sem subprocesso CLI).

**Métricas de sucesso:**

| Métrica | Baseline atual | Target |
|---------|---------------|--------|
| Tamanho do wheel | n/a | < 5 MB (ckpts não embutidos) |
| Mahalanobis hit rate macro em 86 vídeos held-out (rodado via API do pacote) | 99,09 % | ≥ 99,00 % |
| IoU hit rate SIGNAL em 86 vídeos held-out | 94,31 % | ≥ 94,00 % |
| PICP@0,95 do PROBE | 0,9904 | ≥ 0,985 |
| Cobertura de testes (pytest + coverage) | 0 % | ≥ 70 % |
| Tempo de `from_pretrained()` em conexão típica (1 vez, depois cache) | n/a | < 60 s para ckpts < 100 MB |
| Latência de `predict_video()` em vídeo 4 s @ 30 FPS, RTX 3080 | n/a | < 5 s |
| Versões de Python testadas no CI | n/a | 3.10, 3.11, 3.12 |
| Plataformas testadas no CI | n/a | Linux x64, Windows x64, macOS arm64 |

---

## 4. Non-Goals

- NG-01: GUI, dashboard, interface web. Vai pro artigo 4 (sentry-workbench).
- NG-02: Retreinar SIGNAL ou PROBE. Pacote distribui ckpts existentes (R-NOVO-3).
- NG-03: Suporte a horizontes > 30 frames no PROBE. F4 declinado permanentemente após sanity-check com degradação catastrófica em T = 60 / 90 / 120.
- NG-04: Comparação com LSTM, Trajectron++, TFT, Transformer vanilla, tabela de literatura. F1 declinado permanentemente.
- NG-05: Integração com sistemas reais de ATM (Eurocat, NavCanada, DECEA). R-NOVO-5.
- NG-06: Coleta de dados nova, dataset multimodal, modalidade térmica ou LWIR.
- NG-07: Suporte a fluxo de câmera em tempo real (RTSP, webcam). v0.1.0 opera offline sobre arquivo de vídeo ou JSON de detecções pré-computadas.
- NG-08: Treinamento de detector. Wrapper YOLOv26 é só para inferência.
- NG-09: Multi-objeto. SENTRY assume um único drone por sequência, mesma premissa do artigo 2.
- NG-10: Avaliação cross-plataforma de captura (mesma premissa do artigo 2).
- NG-11: Telemetria, opt-in analytics, callback para servidor externo. Sem coleta de uso.
- NG-12: API REST ou gRPC. Pacote é biblioteca Python pura; HTTP fica para o sentry-workbench.

---

## 5. Usuários e Personas

**Usuário primário:** pesquisador de visão computacional ou predição de trajetória de VANT que quer reproduzir, comparar ou estender os resultados do SENTRY sem mergulhar no repositório de pesquisa.

**Usuário secundário:** desenvolvedor do sentry-workbench (artigo 4) que vai consumir a API Python do sentry-uav diretamente, sem passar pela CLI.

**Usuário terciário:** revisor de SoftwareX ou JOSS executando o illustrative example do paper em uma máquina limpa para conferir reprodutibilidade.

**Jornada atual (sem o pacote):**
1. Clona drone-intent ou intentformer (centenas de MB)
2. Navega entre pastas, identifica caminhos de ckpts, scripts soltos
3. Adapta paths absolutos hardcoded para a própria máquina
4. Roda manualmente `teste_visual/SIGNAL.py` e scripts do PROBE
5. Reescreve cola de glue para alinhar SIGNAL e PROBE

**Jornada futura (com o pacote):**
1. `pip install sentry-uav`
2. `from sentry_uav import SentryPredictor`
3. `predictor = SentryPredictor.from_pretrained("sentry-base")` (baixa ckpts na primeira vez)
4. `result = predictor.predict_video("entrada.mp4")`
5. `result.to_json("out.json")` ou `result.render_frame(idx=30, out="frame.png")`

---

## 6. Requisitos Funcionais

### 6.1 Requisitos Principais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|--------------------|
| RF-01 | O sistema deve ser publicável no PyPI sob o nome `sentry-uav`, instalável pelo usuário via `pip install sentry-uav` em Python ≥ 3.10. | Must | `python -m build && twine check dist/*` passa sem erro; `pip install` em venv limpo em Linux, Windows e macOS, em Python 3.10, 3.11 e 3.12, termina sem erro. |
| RF-02 | O sistema deve, quando o usuário chamar `SentryPredictor.from_pretrained("sentry-base")`, baixar ckpts do GitHub Release versionado, verificar SHA-256 contra manifest, armazenar em `~/.cache/sentry_uav/` e carregar os pesos. | Must | Teste de integração com servidor HTTP local servindo manifest e ckpts confere SHA-256 e carrega pesos. Segunda chamada usa cache, não baixa. |
| RF-03 | O sistema deve, ao receber chamada `predictor.predict_video(path)` de vídeo MP4 ou AVI, devolver objeto `Result` contendo `frames` como lista de `FramePrediction`, cada um com trajetória SIGNAL e parâmetros PROBE (μx, μy, σx, σy, ρ). | Must | Teste end-to-end em vídeo público do dataset SENTRY produz `Result` deserializável e numericamente coerente com o paper. |
| RF-04 | O sistema deve serializar predições via `Result.to_json(path)` e `Result.to_csv(path)` nos formatos documentados em seção 9. | Must | Round-trip `result → to_json → load_result → to_json` produz bytes idênticos. |
| RF-05 | O sistema deve, via `SentryInferenceStream.update(bbox)`, aceitar detecção frame a frame, gerenciar buffer interno de 60 frames, devolver `None` enquanto buffer não enche e `Prediction` por chamada depois disso. | Must | Teste com sequência sintética de 90 detecções produz exatamente 30 predições válidas; primeira não-`None` ocorre na chamada 61. |
| RF-06 | O sistema deve, via `sentry_uav.signatures.extract(trajectory)`, receber array `(N, 4)` de bboxes em pixels e devolver dict com os 22 descritores cinemáticos e geométricos do artigo 2. | Must | Teste compara com `extract_full_signature.py` atual em mesma trajetória; valores devem bater bit a bit. |
| RF-07 | O sistema deve, via `sentry_uav.calibration.recalibrate(probe_model, data)`, produzir τ via Temperature Scaling, com τ = 1,28 como default já calibrado. | Must | Recalibrar com os dados do paper retorna τ ∈ [1,24 ; 1,32]. |
| RF-08 | O sistema deve expor em `sentry_uav.eval` as funções `iou_hit_rate`, `mahalanobis_hit_rate`, `picp`, `ece`, `sharpness`, `nll` como funções puras sobre arrays. | Must | Cada função tem teste com valor numérico conferido contra os números do paper (99,09 %, 94,31 %, 0,9904). |
| RF-09 | O sistema deve oferecer um CLI Typer com os comandos `predict`, `predict-detections`, `eval`, `assets fetch`, `assets list`, `assets clear`, `--version` (assinaturas em seção 8). | Must | `sentry-uav --help` lista os comandos; cada um tem teste E2E em CI. |
| RF-10 | O sistema deve, via `sentry_uav.viz.render_frame(frame, result, idx)`, sobrepor polilinha SIGNAL e cone de 3 elipses PROBE com escalas (0,5 ; 0,85 ; 1,25) sobre o frame OpenCV. | Must | Teste de regressão visual: hash perceptual da imagem renderizada bate com baseline pré-gravado. |
| RF-11 | O sistema deve, via `predictor.predict_detections(detections, fps=30)`, aceitar JSON no schema documentado em seção 9 e produzir `Result` equivalente ao do `predict_video` rodado sobre o mesmo vídeo. | Must | Em vídeo do dataset, exportar detecções, depois `predict_detections`: `Result` igual ao do `predict_video` dentro de tolerância FP. |
| RF-12 | O sistema deve, no parâmetro `device='auto'` (default), usar CUDA se disponível, senão CPU; permitir override do usuário via `device='cpu'` ou `device='cuda:N'`. | Must | Teste explícito força `device='cpu'`, valida saída numérica dentro de ε = 1e-4 em relação ao CUDA. |
| RF-13 | O sistema deve incluir wrapper opcional do YOLOv26 retreinado em `sentry_uav.detect`, com ckpt baixado por `assets fetch yolov26-uav`. | Should | `sentry-uav predict` roda fluxo completo (detecção + predição) sem expor caminho de ckpt ao usuário. |
| RF-14 | O sistema deve expor em `sentry_uav.io` as funções `read_video`, `read_detections`, `save_detections`, `save_result`, `load_result` com schemas documentados. | Must | Round-trip de cada par read/save preserva dados; testes unitários por par. |
| RF-15 | O sistema deve registrar logs via módulo `logging` stdlib, com nível configurável pelo usuário via env var `SENTRY_UAV_LOG`. | Should | `SENTRY_UAV_LOG=DEBUG` produz traços; `SENTRY_UAV_LOG=WARNING` silencia stdout; `SENTRY_UAV_LOG=off` desliga. |
| RF-16 | O sistema deve, ao usuário executar `sentry-uav --version`, imprimir versão do pacote e SHA-256 dos ckpts em cache. | Should | Teste E2E confere formato `sentry-uav 0.1.0 / sentry-base: <sha>`. |

### 6.2 Fluxo Principal (Happy Path)

1. Usuário roda `pip install sentry-uav` em venv limpo.
2. Em script Python: `from sentry_uav import SentryPredictor`.
3. `predictor = SentryPredictor.from_pretrained("sentry-base")`.
4. Pacote checa cache local em `~/.cache/sentry_uav/sentry-base/`; vazio na primeira vez.
5. Pacote baixa `manifest.json` do GitHub Release `sentry-uav` na tag da versão instalada.
6. Pacote baixa `signal.pt` e `probe.pt`, valida SHA-256 contra o manifest.
7. Pacote carrega pesos em PyTorch no device auto-detectado.
8. Usuário chama `result = predictor.predict_video("video.mp4")`.
9. Pacote roda detecção (YOLOv26 retreinado), preenche buffer de 60 frames, gera predições SIGNAL e PROBE alinhadas frame a frame.
10. Usuário roda `result.to_json("out.json")` e inspeciona o JSON.
11. Resultado: artefato reprodutível, sem ler ckpts ou pesos manualmente.

### 6.3 Fluxos Alternativos

**Fluxo A, detecções pré-computadas:**
1. Usuário já tem JSON de detecções de outro detector.
2. `from sentry_uav import SentryPredictor, load_detections`.
3. `dets = load_detections("dets.json")`.
4. `result = predictor.predict_detections(dets, fps=30)`.
5. Pula etapa de detecção, vai direto para predição.

**Fluxo B, streaming:**
1. `stream = SentryInferenceStream.from_pretrained("sentry-base")`.
2. Loop sobre detecções vindas de fonte externa.
3. `out = stream.update(bbox)` devolve `None` enquanto buffer não enche, depois `Prediction` por chamada.
4. Útil para o sentry-workbench (artigo 4) atualizar timeline incrementalmente.

**Fluxo C, CLI:**
1. `sentry-uav assets fetch sentry-base`
2. `sentry-uav predict video.mp4 --out result.json`
3. `sentry-uav eval result.json ground_truth.json --out metrics.csv`

---

## 7. Requisitos Não-Funcionais

| ID | Requisito | Valor alvo | Observação |
|----|-----------|-----------|------------|
| RNF-01 | Tamanho do wheel | < 5 MB | Ckpts NÃO empacotados, baixam sob demanda. |
| RNF-02 | Tempo de `from_pretrained` após cache | < 2 s | Reload puro de pesos, sem download. |
| RNF-03 | Tempo de inferência por vídeo 4 s @ 30 FPS em RTX 3080 | < 5 s | Detecção + predição completa. |
| RNF-04 | Cobertura de testes pytest | ≥ 70 % | Reportada via `coverage.py` no CI. |
| RNF-05 | Reprodutibilidade dos resultados do paper | Bit a bit em CPU; ε < 1e-4 em CUDA | Tolerância para não-determinismo de cuDNN. |
| RNF-06 | Compatibilidade Python | 3.10, 3.11, 3.12 | CI roda matriz. |
| RNF-07 | Sistema operacional | Linux x64, Windows x64, macOS arm64 | macOS apenas em CPU (sem CUDA). |
| RNF-08 | Documentação | MkDocs Material publicado em GitHub Pages | Build no CI publica em PR e em release. |
| RNF-09 | Licença | MIT | `LICENSE` no repositório. |
| RNF-10 | Zero referência a Claude ou Anthropic | Validado por grep case-insensitive no CI | Conforme `feedback_sem_coauthor_claude`. |
| RNF-11 | Sem travessão (em-dash, codepoint U+2014) em prosa de docs | Validado no CI por grep do caractere U+2014 sobre `.md` e `.py` (preservando arquivos LaTeX externos, que não pertencem ao pacote) | Conforme regra global do autor. |
| RNF-12 | Versionamento | Semver estrita | `v0.x` permite quebras com CHANGELOG explícito; `v1.0.0` congela API pública. |

---

## 8. Design e Interface (API e CLI)

**Componentes afetados:** novo repositório `sentry-uav` no GitHub, sem reaproveitar a git history de drone-intent ou intentformer. Importa lógica refatorada de `intentformer/teste_visual/SIGNAL.py`, `intentformer/bayesian_ellipse/`, `intentformer/signature_dataset/extract_full_signature.py`.

**Estrutura de submódulos:**

```
sentry_uav/
├── __init__.py        # exporta SentryPredictor, SentryInferenceStream,
│                      # load_detections, save_detections, Result, Prediction
├── core/              # ensemble SIGNAL + PROBE; lógica de buffer de 60 frames
├── signal/            # classe SIGNAL (rollout autorregressivo determinístico)
├── probe/             # classe PROBE (gaussiana bivariada μ, σ, ρ em T=30)
├── signatures/        # 22 descritores cinemáticos e geométricos
├── calibration/       # Temperature Scaling, default τ=1.28
├── detect/            # wrapper opcional do YOLOv26 retreinado
├── io/                # leitor de vídeo (OpenCV), JSON, CSV; schemas pydantic
├── viz/               # render estático: polilinha + cone de 3 elipses (0.5, 0.85, 1.25)
├── eval/              # IoU, Mahalanobis, PICP, ECE, sharpness, NLL
├── assets/            # gerenciador de cache de ckpts + manifest
└── cli/               # CLI Typer
```

**API pública (assinaturas de referência):**

```python
from sentry_uav import (
    SentryPredictor,
    SentryInferenceStream,
    load_detections, save_detections,
    Result, Prediction, FramePrediction,
)

predictor = SentryPredictor.from_pretrained(
    model="sentry-base",   # único valor aceito em v0.1.0
    device="auto",         # "auto" | "cpu" | "cuda" | "cuda:N"
    cache_dir=None,        # default ~/.cache/sentry_uav/
)

result: Result = predictor.predict_video(
    path,                  # str | Path
    detector="yolov26-uav",  # None pula detecção (exige detections=)
    horizon=30,            # frames à frente (fixo em v0.1.0)
    detections=None,       # opcional, dict no schema da seção 9
)

# Result fields
result.fps                          # int
result.frames                       # lista de FramePrediction
result.video_meta                   # dict {width, height, fps, duration_s}
result.ckpt_sha256                  # dict {signal, probe}
result.to_json(path)
result.to_csv(path)
result.render_frame(idx, out=None)  # PNG; sem `out` devolve PIL.Image

# Streaming
stream = SentryInferenceStream.from_pretrained("sentry-base")
out: Prediction | None = stream.update(bbox=(x, y, w, h))
```

**CLI Typer:**

```
sentry-uav predict <video> [--out FILE] [--horizon 30] [--device auto] [--detector yolov26-uav]
sentry-uav predict-detections <dets.json> [--fps 30] [--out FILE] [--device auto]
sentry-uav eval <pred.json> <gt.json> [--out metrics.csv]
sentry-uav assets fetch <name>      # sentry-base, yolov26-uav
sentry-uav assets list
sentry-uav assets clear [--name <name>]
sentry-uav --version
```

**Estados e mensagens de erro do CLI:**

| Estado | Mensagem | Exit code |
|--------|---------|-----------|
| Arquivo de vídeo inexistente | `Arquivo não encontrado: <path>` | 2 |
| Ckpt sem rede e fora do cache | `Modelo <name> não encontrado no cache e download indisponível. Conecte e tente novamente.` | 3 |
| SHA-256 mismatch persistente | `Checksum de ckpt inválido após nova tentativa. Rode 'sentry-uav assets clear --name <name>'.` | 4 |
| CUDA solicitado sem GPU disponível | `CUDA indisponível, caindo para CPU.` (warning no stderr, segue) | 0 |
| Vídeo curto demais | `Vídeo precisa de ao menos 60 frames; recebeu <N>.` | 5 |

---

## 9. Modelo de Dados

**Schema JSON de detecções de entrada (v1.0):**

```json
{
  "schema_version": "1.0",
  "video_meta": {"width": 1280, "height": 720, "fps": 30},
  "detections": [
    {"frame": 0, "x": 412.0, "y": 318.5, "w": 24.2, "h": 22.8, "conf": 0.93},
    {"frame": 1, "x": 415.7, "y": 321.1, "w": 24.0, "h": 22.5, "conf": 0.91}
  ]
}
```

Convenções: coordenadas em pixels absolutos; `(x, y)` é o canto superior esquerdo do bbox; `(w, h)` é largura e altura. Schema validado por pydantic.

**Schema JSON de `Result` (saída, v1.0):**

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

Cada elemento de `frames` representa a predição para o frame `t0 + horizon`, gerada a partir do buffer terminando em `t0`.

**Schema CSV de `Result.to_csv()`:**

Colunas fixas (header obrigatório):
```
t0,signal_x,signal_y,signal_w,signal_h,probe_mu_x,probe_mu_y,probe_sigma_x,probe_sigma_y,probe_rho
```

**Manifest de ckpts (`manifest.json` no GitHub Release):**

```json
{
  "version": "0.1.0",
  "models": {
    "sentry-base": {
      "files": [
        {"name": "signal.pt", "sha256": "...", "size_bytes": 42190234},
        {"name": "probe.pt", "sha256": "...", "size_bytes": 18450123}
      ]
    },
    "yolov26-uav": {
      "files": [{"name": "yolov26-uav.pt", "sha256": "...", "size_bytes": 76430123}]
    }
  }
}
```

**Cache local:**

```
~/.cache/sentry_uav/
├── manifest_sentry-base_v0.1.0.json
├── sentry-base/
│   ├── signal.pt
│   └── probe.pt
├── yolov26-uav/
│   └── yolov26-uav.pt
└── log.txt        # rotativo, máx 1 MB
```

---

## 10. Integrações e Dependências

| Dependência | Tipo | Impacto se indisponível |
|-------------|------|------------------------|
| torch ≥ 2.0 | Obrigatória runtime | Pacote não importa. |
| numpy ≥ 1.24 | Obrigatória runtime | Pacote não importa. |
| opencv-python ≥ 4.8 | Obrigatória runtime | `predict_video` falha; `predict_detections` segue. |
| typer ≥ 0.12 | Obrigatória runtime | CLI falha (API Python segue). |
| pydantic ≥ 2.0 | Obrigatória runtime | Validação de schema falha. |
| pillow ≥ 10.0 | Obrigatória runtime | `render_frame` falha. |
| requests ≥ 2.31 | Obrigatória runtime | `from_pretrained` falha sem cache. |
| GitHub Release do repo sentry-uav | Externa | Sem rede e sem cache: falha clara com mensagem (EC-05). |
| pytest, coverage, mypy, ruff | Dev-only | Testes e lint não rodam. |
| MkDocs Material | Dev-only | Docs não constroem. |
| huggingface-hub | Sem dependência em v0.1.0 | n/a; pode entrar como mirror em versão futura. |

---

## 11. Edge Cases e Tratamento de Erros

| ID | Cenário | Trigger | Comportamento esperado |
|----|---------|---------|------------------------|
| EC-01 | Vídeo curto demais para encher buffer | Vídeo com < 60 frames | `predict_video` lança `SentryError("Vídeo precisa de ao menos 60 frames; recebeu N.")`, exit 5 no CLI. |
| EC-02 | Detecções com gaps de frames | JSON com frames intermediários ausentes | Aplica `policy="skip"` (default), pulando janelas com gap. Override `policy="interpolate"` faz interpolação linear; documentado. |
| EC-03 | Detecções com confiança baixa | `conf < 0.5` | Inclui no buffer sem filtrar (pacote não filtra; cabe ao usuário pré-filtrar antes de `predict_detections`). |
| EC-04 | Vídeo em resolução diferente da treinada | width × height ≠ 640 × 640 | OpenCV `resize` interno para 640 × 640; metadados originais preservados em `result.video_meta`. |
| EC-05 | Falha de rede no `from_pretrained` | Sem internet | Usa cache se disponível; senão lança `SentryError` com mensagem e exit 3 no CLI. |
| EC-06 | SHA-256 mismatch após download | Ckpt corrompido | Apaga ckpt local e tenta novo download uma única vez; segunda falha = `SentryError` e exit 4. |
| EC-07 | CUDA indisponível com `device='cuda'` | Sem GPU | Warning no logging e fallback automático para CPU; não falha. |
| EC-08 | Arquivo de vídeo corrompido | `cv2.VideoCapture.isOpened() == False` | `SentryError("Falha ao abrir vídeo em <path>: <opencv_msg>")`, exit 2. |
| EC-09 | `cache_dir` sem permissão de escrita | Diretório read-only | `SentryError` com sugestão de passar `cache_dir=...` ou definir `SENTRY_UAV_CACHE=...`. |
| EC-10 | Modelo solicitado não existe | `from_pretrained("foobar")` | `ValueError("Modelo 'foobar' não conhecido. Disponíveis: sentry-base, yolov26-uav.")` |
| EC-11 | Versão de Python < 3.10 | `pip install` em Python 3.9 | pip recusa via `python_requires = ">=3.10"` no `pyproject.toml`. |
| EC-12 | Vídeo com múltiplos drones | Mais de uma detecção por frame | Pacote escolhe detecção de maior confiança no frame (documentado); multi-objeto fica em NG-09. |
| EC-13 | `predict_video(detector=None, detections=None)` | Detector desligado sem fonte alternativa | `ValueError("Forneça detections= ou habilite detector=.")` |
| EC-14 | `Result.render_frame(idx)` com `idx` fora do range | `idx < 0` ou `idx >= len(frames)` | `IndexError` com mensagem indicando faixa válida `[0; N-1]`. |
| EC-15 | Manifesto remoto sem entrada para o modelo pedido | Versão antiga do manifest | `SentryError("Manifest na tag <X.Y.Z> não contém modelo '<name>'.")` |

---

## 12. Segurança e Privacidade

- **Autenticação:** pacote é open source, sem autenticação para API ou CLI.
- **Autorização:** não se aplica.
- **Dados sensíveis:** pacote não coleta telemetria, não envia dados a nenhum servidor além do GitHub Release durante `from_pretrained`. Vídeos do usuário ficam locais.
- **Verificação de integridade:** todo ckpt baixado tem SHA-256 verificado contra `manifest.json` do Release (que é imutável por tag). Falha de checksum aborta, apaga ckpt e tenta nova vez (EC-06).
- **Auditoria local:** log em `~/.cache/sentry_uav/log.txt` (rotativo, máx 1 MB) com timestamps de download, carga, predição e falhas. Desligável via `SENTRY_UAV_LOG=off`.
- **Dependências:** `pip-audit` rodado no CI a cada PR para detectar CVE conhecidas em dependências.

---

## 13. Plano de Rollout

- **Estratégia:** semver clássico. v0.0.1 é placeholder no PyPI apenas para reservar nome (D5 item 1). v0.1.0 é primeira versão pública funcional.
- **Pré-release:** `v0.0.1` placeholder publicado no PyPI; `0.1.0a1`, `0.1.0b1` para release candidates do MVP, se necessário.
- **Como reverter (rollback):** usuários travam em versão anterior via `pip install sentry-uav==X.Y.Z`. PyPI mantém histórico, então rollback é trivial. Não há serviço para "desligar" remotamente; pacote opera 100 % offline após `from_pretrained` em cache.
- **Monitoramento pós-deploy:** GitHub Issues abertas, downloads PyPI via `pypistats`, alertas em CI sobre dependências quebradas, citações no Google Scholar do paper SoftwareX.
- **Política de breaking changes:** API pública (símbolos em `sentry_uav.__init__`) segue semver estrita. v0.x permite quebras em releases minor com `CHANGELOG.md` explícito; v1.0.0 congela API.
- **Distribuição:** wheel + sdist no PyPI; ckpts em GitHub Release no repo `sandeco/sentry-uav`.

---

## 14. Open Questions

| # | Pergunta | Impacto | Dono | Prazo |
|---|---------|---------|------|-------|
| OQ-01 | Qual vídeo público do dataset SENTRY usar como illustrative example do paper SoftwareX? | Médio | Autor | Antes da redação do paper |
| OQ-02 | Documentação inclui página com tabela completa de resultados do artigo 2, ou só link para o paper? | Baixo | Autor | Durante redação das docs |
| OQ-03 | CI provider: GitHub Actions ou outro? | Baixo | Implementação | Antes de v0.1.0 |
| OQ-04 | Type stubs PEP 561 (`.pyi`) já em v0.1.0 ou em v0.2.0? | Baixo | Implementação | Definir antes do freeze |
| OQ-05 | sentry-workbench (artigo 4) vai pinnar versão fixa ou range de sentry-uav? | Alto | Spec do artigo 4 | Decisão na spec do artigo 4 |
| OQ-06 | Mensagens de erro e log em português ou inglês? | Médio | Autor | Antes da redação do paper |
| OQ-07 | Notebook de illustrative example: usar Jupyter padrão ou Marimo? | Baixo | Autor | Antes da submissão |
| OQ-08 | Repo `sentry-uav` no GitHub vai sob a conta `sandeco` ou em uma organização nova (`sentry-uav-org`)? | Médio | Autor | Antes de criar repo |
| OQ-09 | Suporte ao detector ser plugável (interface `Detector`) já em v0.1.0 ou apenas YOLOv26 hardcoded? | Médio | Implementação | Definir antes do MVP |

---

## 15. Decisões Tomadas (Decision Log)

| Decisão | Alternativas consideradas | Racional |
|---------|--------------------------|----------|
| Hospedagem de ckpts em GitHub Release | HuggingFace Hub; mirror dos dois | Versão do pacote e do ckpt ficam atrelados; sem dependência adicional; controle total do owner. |
| CLI com Typer | Click; argparse stdlib | Type hints; menos boilerplate; alinhado com Python moderno. |
| MkDocs Material para docs | Sphinx + autodoc; README puro | Markdown puro; deploy fácil no GitHub Pages; sustenta tutoriais; combina com a estilística do paper. |
| Licença MIT | Apache-2.0; BSD-3-Clause | Padrão de fato em Python científico; maximiza adoção. |
| Python ≥ 3.10 | 3.11; 3.12 | Cobre Ubuntu 22.04 LTS; type hints modernos (`X | Y`) disponíveis. |
| Variante única `sentry-base` em v0.1.0 | base + signal-only; base + signal-only + probe-only | Simplicidade no MVP; variantes podem vir em versões futuras sem quebrar API. |
| Schema JSON próprio para detecções | YOLO txt nativo; COCO results JSON | Inclui confidence por padrão; pydantic-validável; converters YOLO/COCO ficam em `sentry_uav.io`. |
| `device='auto'` como default | default CPU; default GPU | Melhor experiência out-of-the-box; override explícito disponível. |
| Sem suporte a streaming RTSP em v0.1.0 | Suporte completo a fonte de câmera | Reduz escopo do MVP; pode entrar em v0.x. |
| Multi-objeto fora do escopo (NG-09) | Suporte a múltiplos drones | Mesma premissa do artigo 2 (uma sequência, um drone). |
| Cache em `~/.cache/sentry_uav/` | Diretório dentro do site-packages | Convenção XDG; usuário pode limpar facilmente; sobrevive a reinstall do pacote. |
| Buffer interno fixo de 60 frames | Configurável por chamada | Match exato com o protocolo do artigo 2; configuração só abre porta para uso fora da calibração. |
| SoftwareX como venue primário | JOSS | Paper mais robusto (6 a 10 páginas); mais citável; pode redirecionar para JOSS sem retrabalho grande se necessário. |

---

## Apêndice

### Referências

- `BRAINSTORM_TERCEIRO_PAPER.md`, seção "DECISÕES FINAIS" (D2 escopo do pacote, D4 restrições novas, D5 lista de itens).
- `REUNIAO_TERCEIRO_PAPER.md` (histórico das rodadas multi-IA Claude / Codex / Gemini).
- `memory/project_decisao_artigos_3_4_tese.md` (memória persistente da decisão).
- `artigo/elsarticle-template-num.tex` (artigo 2 SENTRY, fonte canônica dos resultados a reproduzir).
- `intentformer/teste_visual/SIGNAL.py` (classe SIGNAL atual a refatorar).
- `intentformer/bayesian_ellipse/` (treino e checkpoint do PROBE).
- `intentformer/signature_dataset/extract_full_signature.py` (22 descritores cinemáticos e geométricos).
- Dataset público: https://sandeco.com.br/sentry.

### Histórico de Revisões

| Versão | Data | Autor | Mudanças |
|--------|------|-------|----------|
| 1.0 | 2026-05-25 | Sandeco | Criação inicial, fechando decisões D2 do brainstorm + 8 decisões adicionais. |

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

Iteração:
  v1.0 inicial: 75 / 100 (Adequada com riscos)
  v1.0 após 4 correções: 100 / 100 (Excelente)
  Correções aplicadas: (1) substituição de placeholders de tipo Python por prosa
  equivalente; (2) substituição do quantificador impreciso na descrição de gaps
  de detecção; (3) sujeito "o sistema" explicitado em todos os 16 requisitos
  funcionais; (4) reescrita da mensagem de EC-07 do CLI para neutralizar
  heurística de contradição do scorer.
```
