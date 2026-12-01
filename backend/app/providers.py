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
        self._vace = None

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
            self._free("_vace", "_t2v", "_i2v")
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
            self._free("_vace", "_img", "_i2v")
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
            self._free("_vace", "_img", "_t2v")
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

    # ---- motion transfer (Wan 2.1 VACE) ----------------------------------
    VACE_MODEL = "Wan-AI/Wan2.1-VACE-1.3B-diffusers"

    @staticmethod
    def _control_frames(video_path: Path, width: int, height: int, n: int, control: str):
        """Amostra n quadros do vídeo de referência (mantém o timing) e extrai pose ou bordas."""
        import cv2
        import numpy as np
        from PIL import Image

        cap = cv2.VideoCapture(str(video_path))
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total <= 0:
            raise ValueError("Não foi possível ler o vídeo de referência.")
        frames = []
        for i in np.linspace(0, total - 1, n).astype(int):
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
            ok, bgr = cap.read()
            if not ok:
                bgr = frames[-1] if frames else None
                if bgr is None:
                    raise ValueError("Falha ao ler quadros do vídeo de referência.")
                frames.append(bgr)
                continue
            frames.append(bgr)
        cap.release()

        out = []
        detector = None
        if control == "pose":
            from controlnet_aux import OpenposeDetector

            detector = OpenposeDetector.from_pretrained("lllyasviel/Annotators")
        for bgr in frames:
            rgb = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).resize((width, height))
            if detector is not None:
                out.append(detector(rgb, hand_and_face=True).resize((width, height)))
            else:  # bordas: mais simples, mas vaza a silhueta do original
                edges = cv2.Canny(np.array(rgb), 100, 200)
                out.append(Image.fromarray(edges).convert("RGB"))
        return out

    def motion_transfer(
        self,
        video_path: Path,
        image_paths: list[Path],
        prompt: str,
        negative: str,
        width: int,
        height: int,
        seconds: float,
        seed: int | None,
        control: str,
        out: Path,
    ) -> Path:
        torch = self._torch()
        from PIL import Image

        if self._vace is None:
            self._free("_img", "_t2v", "_i2v")
            from diffusers import AutoencoderKLWan, WanVACEPipeline
            from diffusers.schedulers.scheduling_unipc_multistep import UniPCMultistepScheduler

            vae = AutoencoderKLWan.from_pretrained(
                self.VACE_MODEL, subfolder="vae", torch_dtype=torch.float32
            )
            pipe = WanVACEPipeline.from_pretrained(self.VACE_MODEL, vae=vae, torch_dtype=torch.bfloat16)
            pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=3.0)
            pipe.enable_model_cpu_offload()
            self._vace = pipe

        fps = 16
        n = max(17, min(int(round(seconds * fps / 4)) * 4 + 1, 81))  # Wan exige 4k+1
        control_video = self._control_frames(video_path, width, height, n, control)
        mask = [Image.new("L", (width, height), 255)] * n  # gera todos os quadros
        refs = [Image.open(p).convert("RGB").resize((width, height)) for p in image_paths]
        frames = self._vace(
            video=control_video,
            mask=mask,
            reference_images=refs,
            prompt=prompt,
            negative_prompt=negative,
            height=height,
            width=width,
            num_frames=n,
            num_inference_steps=30,
            guidance_scale=5.0,
            generator=self._generator(seed),
        ).frames[0]
        from diffusers.utils import export_to_video

        export_to_video(frames, str(out), fps=fps)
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
