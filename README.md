---
title: Higgs Free
emoji: 🎬
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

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
| Motion transfer (vídeo de referência + imagens de personagem, via Wan 2.1 VACE 1.3B; controle por pose ou bordas) | pronto, **não testado**; exige GPU local (~12 GB+) |
| 14 templates de motion transfer (dança, performance, ação, cinema, câmera, moda, pets) | pronto, textos próprios |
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

## Site gratuito (Hugging Face Spaces)

O `Dockerfile` da raiz sobe site e API juntos, sem GPU, usando a Hugging Face Inference API.

1. Crie uma conta em huggingface.co e um token de leitura em Settings → Access Tokens.
2. New Space → SDK **Docker** → Blank → hardware **CPU basic (free)**.
3. Em Settings → Variables and secrets, crie o secret `HF_TOKEN` com o seu token.
4. Envie este repositório para o Space: `git remote add space https://huggingface.co/spaces/SEU_USUARIO/higgs-free && git push space main`
5. Aguarde o build. O site abre em `https://SEU_USUARIO-higgs-free.hf.space`.

Limites do plano gratuito: o Space dorme quando fica sem uso, os arquivos gerados somem se ele reiniciar,
e a Inference API tem cota e fila.

## Site gratuito sem Docker (Render)

1. Crie uma conta em render.com e um token de leitura em huggingface.co → Settings → Access Tokens.
2. No Render: **New → Blueprint**, conecte este repositório do GitHub. O arquivo `render.yaml` configura tudo (plano free).
3. Quando pedir, informe o valor de `HF_TOKEN` (seu token da Hugging Face).
4. Aguarde o build. O site abre em `https://higgs-free.onrender.com` (ou o nome que o Render atribuir).

Limites do plano gratuito: o serviço dorme após ~15 min sem uso (acorda em cerca de 1 min) e os arquivos gerados
somem a cada reinício. Se o build reclamar de `npm`, defina também a variável `NODE_VERSION=22` no serviço.

## Motion transfer

Aba **Motion**: envie um vídeo com o movimento desejado e de 1 a 3 imagens de personagens. O app extrai a pose
(ou as bordas) do vídeo, amostrando os quadros para manter o timing, e gera um novo vídeo com o seu personagem
fazendo o mesmo movimento. Nos prompts, `@Video1` é o movimento e `@Image1`, `@Image2`… são os personagens.

- Só funciona com `PROVIDER=local` (GPU). No Render/Hugging Face grátis a API responde 501.
- Qualidade bem abaixo de serviços comerciais; ~5 s máx. a 480p. Pose pede `controlnet_aux` (baixa um modelo na 1ª vez).
- Use apenas vídeos e imagens que você tem direito de usar. Inspirado no catálogo `harrisliu5525/motion-transfer-examples`
  (que é só uma biblioteca de prompts); os templates daqui foram escritos do zero.
