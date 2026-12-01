"""API FastAPI: geração de imagem/vídeo com fila serial (uma GPU)."""
from __future__ import annotations

import json
import os
import queue
import threading
import time
import traceback
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import presets
from .providers import make_provider

DATA = Path(__file__).resolve().parent.parent / "data"
OUT = DATA / "outputs"
UPLOADS = DATA / "uploads"
CHARS_FILE = DATA / "characters.json"
JOBS_FILE = DATA / "jobs.json"
for d in (OUT, UPLOADS):
    d.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Higgs Free")
app.add_middleware(
    CORSMiddleware, allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(","), allow_methods=["*"], allow_headers=["*"]
)
app.mount("/outputs", StaticFiles(directory=OUT), name="outputs")

provider = make_provider()
jobs: dict[str, dict] = {}
q: "queue.Queue[tuple[str, dict]]" = queue.Queue()
lock = threading.Lock()


# ---------------------------------------------------------------- persistência
def _load(path: Path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def _save_jobs() -> None:
    with lock:
        JOBS_FILE.write_text(json.dumps(jobs, indent=2))


jobs.update(_load(JOBS_FILE, {}))
for j in jobs.values():  # jobs interrompidos por reinício
    if j["status"] in ("queued", "running"):
        j["status"] = "failed"
        j["error"] = "Servidor reiniciado durante o job."


# ---------------------------------------------------------------------- worker
def _worker() -> None:
    while True:
        job_id, params = q.get()
        job = jobs[job_id]
        job["status"] = "running"
        job["started_at"] = time.time()
        _save_jobs()
        try:
            kind = job["kind"]
            seed = params.get("seed")
            if kind == "image":
                w, h = presets.ASPECT_RATIOS_IMAGE[params["aspect"]]
                out = OUT / f"{job_id}.png"
                provider.text_to_image(params["full_prompt"], w, h, seed, out)
            else:
                w, h = presets.ASPECT_RATIOS_VIDEO[params["aspect"]]
                out = OUT / f"{job_id}.mp4"
                if params.get("image_path"):
                    provider.image_to_video(
                        Path(params["image_path"]), params["full_prompt"],
                        presets.NEGATIVE_PROMPT, w, h, params["seconds"], seed, out,
                    )
                else:
                    provider.text_to_video(
                        params["full_prompt"], presets.NEGATIVE_PROMPT,
                        w, h, params["seconds"], seed, out,
                    )
            job["status"] = "done"
            job["output"] = f"/outputs/{out.name}"
        except Exception as e:  # noqa: BLE001
            job["status"] = "failed"
            job["error"] = f"{type(e).__name__}: {e}"
            traceback.print_exc()
        job["finished_at"] = time.time()
        _save_jobs()


threading.Thread(target=_worker, daemon=True).start()


def _enqueue(kind: str, public: dict, params: dict) -> dict:
    job_id = uuid.uuid4().hex[:12]
    jobs[job_id] = {
        "id": job_id, "kind": kind, "status": "queued",
        "created_at": time.time(), "output": None, "error": None, **public,
    }
    _save_jobs()
    q.put((job_id, params))
    return jobs[job_id]


# -------------------------------------------------------------------- personagens
def _chars() -> dict:
    return _load(CHARS_FILE, {})


def _char_description(char_id: str | None) -> tuple[str | None, str | None]:
    if not char_id:
        return None, None
    c = _chars().get(char_id)
    if not c:
        raise HTTPException(404, "Personagem não encontrado")
    ref = str(UPLOADS / c["image"]) if c.get("image") else None
    return c.get("description"), ref


# -------------------------------------------------------------------------- rotas
@app.get("/api/health")
def health():
    return {"ok": True, "queue": q.qsize()}


@app.get("/api/presets")
def get_presets():
    return {
        "camera": list(presets.CAMERA_PRESETS),
        "vfx": list(presets.VFX_PRESETS),
        "styles": list(presets.STYLE_PRESETS),
        "aspect_video": list(presets.ASPECT_RATIOS_VIDEO),
        "aspect_image": list(presets.ASPECT_RATIOS_IMAGE),
    }


@app.post("/api/generate/image")
def generate_image(
    prompt: str = Form(...),
    aspect: str = Form("1:1"),
    style: str | None = Form(None),
    character_id: str | None = Form(None),
    seed: int | None = Form(None),
):
    if aspect not in presets.ASPECT_RATIOS_IMAGE:
        raise HTTPException(400, "Proporção inválida")
    desc, _ = _char_description(character_id)
    full = presets.build_prompt(prompt, style=style, character_description=desc)
    return _enqueue(
        "image",
        {"prompt": prompt, "aspect": aspect, "style": style},
        {"full_prompt": full, "aspect": aspect, "seed": seed},
    )


@app.post("/api/generate/video")
async def generate_video(
    prompt: str = Form(...),
    aspect: str = Form("16:9"),
    seconds: float = Form(4.0),
    camera: str | None = Form(None),
    vfx: str = Form(""),  # lista separada por vírgulas
    style: str | None = Form(None),
    character_id: str | None = Form(None),
    seed: int | None = Form(None),
    image: UploadFile | None = File(None),
):
    if aspect not in presets.ASPECT_RATIOS_VIDEO:
        raise HTTPException(400, "Proporção inválida")
    seconds = max(1.0, min(seconds, 6.5))
    desc, char_ref = _char_description(character_id)

    image_path: str | None = None
    if image is not None and image.filename:
        suffix = Path(image.filename).suffix.lower() or ".png"
        if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise HTTPException(400, "Formato de imagem não suportado")
        dest = UPLOADS / f"{uuid.uuid4().hex}{suffix}"
        dest.write_bytes(await image.read())
        image_path = str(dest)
    elif char_ref:  # consistência de personagem: usa a referência como 1º frame
        image_path = char_ref

    vfx_list = [v for v in vfx.split(",") if v]
    full = presets.build_prompt(
        prompt, camera=camera, vfx=vfx_list, style=style,
        character_description=None if image_path else desc,
    )
    return _enqueue(
        "video",
        {"prompt": prompt, "aspect": aspect, "seconds": seconds, "camera": camera,
         "vfx": vfx_list, "mode": "i2v" if image_path else "t2v"},
        {"full_prompt": full, "aspect": aspect, "seconds": seconds,
         "seed": seed, "image_path": image_path},
    )


@app.post("/api/generate/lipsync")
def lipsync():
    raise HTTPException(501, "Lip-sync ainda não implementado (veja providers.py).")


@app.get("/api/jobs")
def list_jobs():
    return sorted(jobs.values(), key=lambda j: j["created_at"], reverse=True)


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    if job_id not in jobs:
        raise HTTPException(404, "Job não encontrado")
    return jobs[job_id]


@app.delete("/api/jobs/{job_id}")
def delete_job(job_id: str):
    job = jobs.pop(job_id, None)
    if not job:
        raise HTTPException(404, "Job não encontrado")
    if job.get("output"):
        (OUT / Path(job["output"]).name).unlink(missing_ok=True)
    _save_jobs()
    return {"deleted": job_id}


@app.get("/api/characters")
def list_characters():
    return [{"id": k, **v} for k, v in _chars().items()]


@app.post("/api/characters")
async def create_character(
    name: str = Form(...),
    description: str = Form(""),
    image: UploadFile | None = File(None),
):
    chars = _chars()
    cid = uuid.uuid4().hex[:8]
    fname = None
    if image is not None and image.filename:
        suffix = Path(image.filename).suffix.lower()
        if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise HTTPException(400, "Formato de imagem não suportado")
        fname = f"char_{cid}{suffix}"
        (UPLOADS / fname).write_bytes(await image.read())
    chars[cid] = {"name": name, "description": description, "image": fname}
    CHARS_FILE.write_text(json.dumps(chars, indent=2))
    return {"id": cid, **chars[cid]}


@app.delete("/api/characters/{cid}")
def delete_character(cid: str):
    chars = _chars()
    c = chars.pop(cid, None)
    if not c:
        raise HTTPException(404, "Personagem não encontrado")
    if c.get("image"):
        (UPLOADS / c["image"]).unlink(missing_ok=True)
    CHARS_FILE.write_text(json.dumps(chars, indent=2))
    return {"deleted": cid}


# ---------------------------------------------------------- site estático (deploy)
STATIC = Path(__file__).resolve().parent.parent / "static"
if STATIC.exists():
    app.mount("/", StaticFiles(directory=STATIC, html=True), name="web")
