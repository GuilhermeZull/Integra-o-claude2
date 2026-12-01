# Higgs Free

Estúdio local de imagem e vídeo com IA, inspirado nas funções do Higgsfield, usando só modelos abertos.
Sem assinatura, sem créditos, sem enviar nada para serviço de terceiros (após baixar os pesos uma vez).

## O que tem

| Função | Status |
|---|---|
| Texto → imagem (FLUX.1-schnell, Apache-2.0) | pronto |
| Texto → vídeo (LTX-Video) | pronto |
| Imagem → vídeo (LTX-Video) | pronto |
| 23 presets de câmera (dolly, orbit, pan, crane, FPV, bullet time…) | pronto, via prompt |
| 18 efeitos VFX e 8 estilos | pronto, via prompt |
| Personagens reutilizáveis (descrição + imagem de referência como 1º frame) | pronto |
| Fila de jobs, galeria e histórico | pronto |
| Lip-sync | **não implementado** (gancho em `providers.py`) |

Limitações honestas: os presets de câmera são instruções de texto para modelos que não têm controle
de câmera nativo, então o resultado é menos preciso que o do Higgsfield. A qualidade geral também é menor
que a de modelos comerciais como Sora, Veo ou Kling.

## Requisitos

- GPU NVIDIA com 12 GB+ de VRAM (16 GB+ recomendado), Python 3.10+, Node 20+
- Aceitar a licença do FLUX.1-schnell no Hugging Face e rodar `huggingface-cli login`

## Rodar

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000

# frontend (outro terminal)
cd web
npm install
npm run dev     # http://localhost:3000
```

Na primeira geração os modelos são baixados (vários GB). Só um modelo fica na GPU por vez.

## Estrutura

```
backend/app/presets.py    câmera, VFX, estilos, proporções
backend/app/providers.py  LTX-Video e FLUX (troque aqui para Wan, CogVideoX etc.)
backend/app/main.py       API, fila serial, personagens
web/app/page.tsx          interface
```

## Deploy na Railway

Railway não tem GPU: use `PROVIDER=hf` (Hugging Face Inference API, plano gratuito com limites).

1. Suba o projeto para um repositório no GitHub.
2. No Railway, crie dois serviços a partir do mesmo repositório.
3. **api** (Root Directory `backend`): variáveis `PROVIDER=hf`, `HF_TOKEN=<seu token>`.
   Adicione um Volume montado em `/app/data` e, em Networking, gere um domínio ou use a rede privada.
4. **web** (Root Directory `web`): variável `API_URL=http://<nome-do-servico-api>.railway.internal:8080`
   (ajuste a porta para a que a api mostrar em `PORT`). Gere um domínio público para este serviço.
5. Faça o deploy dos dois. O site fica no domínio do serviço **web**.
