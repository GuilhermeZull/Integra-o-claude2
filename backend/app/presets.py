"""Presets de câmera, VFX e estilos (equivalentes aos controles do Higgsfield).

Cada preset vira um trecho de prompt, pois os modelos abertos não têm
controle de câmera nativo. É uma aproximação, não o mesmo resultado.
"""

CAMERA_PRESETS: dict[str, str] = {
    "static": "static locked-off camera, tripod shot, no camera movement",
    "dolly_in": "slow dolly in, camera pushes smoothly toward the subject",
    "dolly_out": "slow dolly out, camera pulls smoothly away from the subject",
    "zoom_in": "smooth optical zoom in on the subject",
    "zoom_out": "smooth optical zoom out revealing the scene",
    "pan_left": "camera pans left smoothly across the scene",
    "pan_right": "camera pans right smoothly across the scene",
    "tilt_up": "camera tilts up from the ground to the sky",
    "tilt_down": "camera tilts down from the sky to the ground",
    "orbit_left": "camera orbits counter-clockwise around the subject, 360 arc shot",
    "orbit_right": "camera orbits clockwise around the subject, 360 arc shot",
    "crane_up": "crane shot rising up and away, revealing the wider scene",
    "crane_down": "crane shot descending toward the subject",
    "tracking": "tracking shot following the subject from behind at walking pace",
    "side_tracking": "lateral tracking shot moving alongside the subject",
    "handheld": "handheld camera, subtle natural shake, documentary feel",
    "fpv_drone": "fast FPV drone flight, sweeping dynamic movement through the scene",
    "whip_pan": "fast whip pan, motion blur transition",
    "dutch_angle": "tilted dutch angle, slightly rotating camera",
    "low_angle": "low angle hero shot looking up at the subject",
    "overhead": "top-down overhead shot, camera slowly descending",
    "robo_arm": "robotic motion-control arm, precise sweeping curved camera move",
    "bullet_time": "bullet time effect, frozen moment with camera arcing around",
}

VFX_PRESETS: dict[str, str] = {
    "slow_motion": "ultra slow motion, high speed camera look",
    "film_grain": "35mm film grain, cinematic color grade",
    "vhs": "vintage VHS look, scanlines, chromatic aberration",
    "glitch": "digital glitch artifacts, RGB split",
    "neon_glow": "neon glow, vivid cyberpunk lighting",
    "smoke": "drifting volumetric smoke",
    "fire": "flames and embers in the air",
    "rain": "heavy rain, wet reflective surfaces",
    "snow": "falling snow, cold atmosphere",
    "particles": "floating glowing particles and dust",
    "lightning": "lightning flashes illuminating the scene",
    "explosion": "large cinematic explosion with shockwave and debris",
    "lens_flare": "anamorphic lens flare, golden hour backlight",
    "fog": "thick atmospheric fog and god rays",
    "water_splash": "water splashing in slow motion",
    "sparkle": "magical sparkles and shimmering light",
    "black_white": "high contrast black and white, noir look",
    "dreamy": "soft dreamy glow, shallow depth of field",
}

STYLE_PRESETS: dict[str, str] = {
    "cinematic": "cinematic, anamorphic lens, shallow depth of field, film still",
    "realistic": "photorealistic, natural lighting, highly detailed",
    "anime": "anime style, clean lines, vibrant colors",
    "3d_render": "3D render, octane render, soft studio lighting",
    "ugc": "UGC style, shot on smartphone, natural lighting, authentic look",
    "fashion": "high fashion editorial photo, studio lighting",
    "product": "product photography, clean background, soft shadows",
    "noir": "film noir, dramatic shadows, moody",
}

NEGATIVE_PROMPT = (
    "worst quality, low quality, blurry, jittery, distorted, deformed, extra limbs, "
    "watermark, text, logo, inconsistent motion"
)

ASPECT_RATIOS_VIDEO: dict[str, tuple[int, int]] = {
    "16:9": (768, 448),
    "9:16": (448, 768),
    "1:1": (512, 512),
    "4:3": (640, 480),
    "3:4": (480, 640),
}

ASPECT_RATIOS_IMAGE: dict[str, tuple[int, int]] = {
    "1:1": (1024, 1024),
    "16:9": (1344, 768),
    "9:16": (768, 1344),
    "4:3": (1152, 864),
    "3:4": (864, 1152),
    "3:2": (1216, 832),
    "2:3": (832, 1216),
    "21:9": (1536, 640),
}


def build_prompt(
    prompt: str,
    camera: str | None = None,
    vfx: list[str] | None = None,
    style: str | None = None,
    character_description: str | None = None,
) -> str:
    parts = []
    if character_description:
        parts.append(character_description.strip())
    parts.append(prompt.strip())
    if style and style in STYLE_PRESETS:
        parts.append(STYLE_PRESETS[style])
    if camera and camera in CAMERA_PRESETS:
        parts.append(CAMERA_PRESETS[camera])
    for v in vfx or []:
        if v in VFX_PRESETS:
            parts.append(VFX_PRESETS[v])
    return ", ".join(parts)


# Wan 2.1 VACE trabalha em ~480p, múltiplos de 16
ASPECT_RATIOS_MOTION: dict[str, tuple[int, int]] = {
    "16:9": (832, 480),
    "9:16": (480, 832),
    "1:1": (624, 624),
    "4:3": (640, 480),
    "3:4": (480, 640),
}
