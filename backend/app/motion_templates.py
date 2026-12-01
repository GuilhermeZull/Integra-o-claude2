"""Templates de prompt para motion transfer (texto original deste projeto).

Convenção: @Video1 = vídeo de referência do movimento; @Image1, @Image2... = imagens
dos personagens. Antes de ir ao modelo, as referências viram texto simples (resolve_refs).
"""
from __future__ import annotations

import re

TEMPLATES: list[dict] = [
    # dança
    {"id": "dance_studio", "category": "dance", "title": "Dança no estúdio",
     "prompt": "@Image1 performs the full choreography from @Video1 in a bright rehearsal studio. Keep the movement, timing and camera framing of the reference, but the dancer is replaced by the character, with their outfit and hair. Soft window light, mirror on one wall."},
    {"id": "dance_street", "category": "dance", "title": "Dança na rua",
     "prompt": "@Image1 dances the routine from @Video1 on a city street at dusk. Same rhythm and body movement as the reference, warm streetlights, handheld documentary feel."},
    # performance
    {"id": "perf_stage", "category": "performance", "title": "Show no palco",
     "prompt": "@Image1 performs the stage movements from @Video1 under colored spotlights with haze. Preserve the energy, gestures and timing of the reference, wide cinematic framing."},
    {"id": "perf_duo", "category": "performance", "title": "Dupla (2 personagens)",
     "prompt": "@Image1 and @Image2 replace the two performers in @Video1. Each follows the movement of the person they replace, with the same timing and spacing, in a elegant hotel lobby."},
    # ação
    {"id": "action_fight", "category": "action", "title": "Cena de luta",
     "prompt": "@Image1 performs the fight choreography from @Video1 in a rain-soaked alley. Keep every strike, dodge and camera cut timing from the reference, gritty cinematic look."},
    {"id": "action_parkour", "category": "action", "title": "Parkour",
     "prompt": "@Image1 runs and jumps across rooftops following the exact motion of @Video1. Fast tracking camera, golden hour sunlight."},
    # cinematográfico
    {"id": "cine_walk", "category": "cinematic", "title": "Caminhada dramática",
     "prompt": "@Image1 walks through a foggy forest with the posture and pace seen in @Video1. Anamorphic lens, shallow depth of field, muted color grade."},
    {"id": "cine_closeup", "category": "cinematic", "title": "Close-up emotivo",
     "prompt": "@Image1 reproduces the head and shoulder movement of @Video1 in a tight close-up. Soft key light, film grain, quiet atmosphere."},
    # câmera
    {"id": "cam_orbit", "category": "camera", "title": "Órbita ao redor",
     "prompt": "Keep the camera movement of @Video1 exactly, an orbit around the subject, but the subject is @Image1 in a minimalist white studio."},
    {"id": "cam_push", "category": "camera", "title": "Aproximação lenta",
     "prompt": "Follow the slow push-in from @Video1 with @Image1 as the subject, standing in a sunlit room. Smooth, stable motion."},
    # moda
    {"id": "fashion_runway", "category": "fashion", "title": "Passarela",
     "prompt": "@Image1 walks the runway with the stride and turns from @Video1. Clean white runway, flashing cameras in the background, editorial lighting."},
    {"id": "fashion_editorial", "category": "fashion", "title": "Editorial",
     "prompt": "@Image1 strikes the poses and transitions from @Video1 in a studio with a seamless colored backdrop. High-fashion photography lighting."},
    # pets
    {"id": "pet_jump", "category": "pets", "title": "Pet pulando",
     "prompt": "The pet in @Image1 copies the jump and landing from @Video1 in a sunny backyard. Natural fur movement, bright daylight."},
    {"id": "pet_run", "category": "pets", "title": "Pet correndo",
     "prompt": "The pet in @Image1 runs with the gait and speed of @Video1 along a beach at sunrise. Low tracking camera."},
]


def resolve_refs(prompt: str) -> str:
    ordinal = {1: "the character", 2: "the second character", 3: "the third character"}
    prompt = re.sub(r"@Video\d+", "the reference motion", prompt)
    return re.sub(r"@Image(\d+)", lambda m: ordinal.get(int(m.group(1)), "the character"), prompt)


def get_template(template_id: str) -> dict | None:
    return next((t for t in TEMPLATES if t["id"] == template_id), None)
