"""Provedores locais de geração (GPU). Modelos carregados sob demanda."""
from __future__ import annotations

import gc
from pathlib import Path
from typing import Callable

ProgressFn = Callable[[float], None]


class LocalProvider:
    """LTX-Video (vídeo) + FLUX.1-schnell (imagem), ambos abertos."""

    VIDEO_MODEL = "Lightricks/LTX-Video"
    IMAGE_MODEL = "black-forest-labs/FLUX.1-schnell"

    def __init__(self) -> None:
        self._t2v = None
        self._i2v = None
        self._img = None

    # ---- utilidades -----------------------------------------------------
    @staticmethod
    def _torch():
        import torch

        return torch

    def _free(self, *names: str) -> None:
        for n in names:
            setattr(self, n, None)
        gc.collect()
        torch = self._torch()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def _generator(self, seed: int | None):
        torch = self._torch()
        if seed is None:
            return None
        return torch.Generator(device="cpu").manual_seed(seed)

    # ---- imagem ---------------------------------------------------------
    def text_to_image(
        self, prompt: str, width: int, height: int, seed: int | None, out: Path
    ) -> Path:
        torch = self._torch()
        if self._img is None:
            self._free("_t2v", "_i2v")
            from diffusers import FluxPipeline

            pipe = FluxPipeline.from_pretrained(self.IMAGE_MODEL, torch_dtype=torch.bfloat16)
            pipe.enable_model_cpu_offload()
            self._img = pipe
        image = self._img(
            prompt=prompt,
            width=width,
            height=height,
            guidance_scale=0.0,
            num_inference_steps=4,
            max_sequence_length=256,
            generator=self._generator(seed),
        ).images[0]
        image.save(out)
        return out

    # ---- vídeo ----------------------------------------------------------
    @staticmethod
    def _frames_for(seconds: float, fps: int = 24) -> int:
        n = int(round(seconds * fps / 8)) * 8 + 1  # LTX exige 8k+1
        return max(25, min(n, 161))

    def text_to_video(
        self,
        prompt: str,
        negative: str,
        width: int,
        height: int,
        seconds: float,
        seed: int | None,
        out: Path,
    ) -> Path:
        torch = self._torch()
        if self._t2v is None:
            self._free("_img", "_i2v")
            from diffusers import LTXPipeline

            pipe = LTXPipeline.from_pretrained(self.VIDEO_MODEL, torch_dtype=torch.bfloat16)
            pipe.enable_model_cpu_offload()
            pipe.vae.enable_tiling()
            self._t2v = pipe
        frames = self._t2v(
            prompt=prompt,
            negative_prompt=negative,
            width=width,
            height=height,
            num_frames=self._frames_for(seconds),
            num_inference_steps=40,
            generator=self._generator(seed),
        ).frames[0]
        return self._export(frames, out)

    def image_to_video(
        self,
        image_path: Path,
        prompt: str,
        negative: str,
        width: int,
        height: int,
        seconds: float,
        seed: int | None,
        out: Path,
    ) -> Path:
        torch = self._torch()
        from PIL import Image

        if self._i2v is None:
            self._free("_img", "_t2v")
            from diffusers import LTXImageToVideoPipeline

            pipe = LTXImageToVideoPipeline.from_pretrained(
                self.VIDEO_MODEL, torch_dtype=torch.bfloat16
            )
            pipe.enable_model_cpu_offload()
            pipe.vae.enable_tiling()
            self._i2v = pipe
        image = Image.open(image_path).convert("RGB").resize((width, height))
        frames = self._i2v(
            image=image,
            prompt=prompt,
            negative_prompt=negative,
            width=width,
            height=height,
            num_frames=self._frames_for(seconds),
            num_inference_steps=40,
            generator=self._generator(seed),
        ).frames[0]
        return self._export(frames, out)

    @staticmethod
    def _export(frames, out: Path) -> Path:
        from diffusers.utils import export_to_video

        export_to_video(frames, str(out), fps=24)
        return out

    # ---- lip-sync (ainda não implementado) ------------------------------
    def lipsync(self, *_args, **_kwargs):
        raise NotImplementedError(
            "Lip-sync ainda não está implementado. Integre um modelo aberto "
            "(ex.: Wav2Lip, SadTalker ou LatentSync) neste método."
        )


class HFProvider:
    """Geração remota via Hugging Face Inference API (sem GPU local).

    Usa o plano gratuito, sujeito a limites de uso e fila. Variável: HF_TOKEN.
    Não testado contra a API real; ajuste os modelos/provedores se necessário.
    """

    VIDEO_MODEL = "Lightricks/LTX-Video"
    IMAGE_MODEL = "black-forest-labs/FLUX.1-schnell"

    def __init__(self) -> None:
        import os

        from huggingface_hub import InferenceClient

        self.client = InferenceClient(token=os.environ.get("HF_TOKEN"))

    def text_to_image(self, prompt, width, height, seed, out):
        img = self.client.text_to_image(
            prompt, model=self.IMAGE_MODEL, width=width, height=height, seed=seed
        )
        img.save(out)
        return out

    def text_to_video(self, prompt, negative, width, height, seconds, seed, out):
        data = self.client.text_to_video(
            prompt, model=self.VIDEO_MODEL, negative_prompt=negative, seed=seed
        )
        Path(out).write_bytes(data)
        return out

    def image_to_video(self, image_path, prompt, negative, width, height, seconds, seed, out):
        data = self.client.image_to_video(
            Path(image_path).read_bytes(), prompt=prompt, model=self.VIDEO_MODEL,
            negative_prompt=negative, seed=seed,
        )
        Path(out).write_bytes(data)
        return out


def make_provider():
    import os

    if os.environ.get("PROVIDER", "local") == "hf":
        return HFProvider()
    return LocalProvider()
