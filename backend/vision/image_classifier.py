from collections import Counter
from pathlib import Path
from typing import Any

from PIL import Image

from backend.agents.gemini_client import GeminiClient


VALID_TYPES = {"shirt", "pants", "dress", "shoes", "jacket", "accessory"}

STYLE_KEYWORDS = {
    "casual": ["casual", "relaxed", "everyday"],
    "formal": ["formal", "office", "tailored", "workwear"],
    "party": ["party", "evening", "statement", "dressy"],
    "sporty": ["sporty", "athleisure", "active", "gym"],
    "streetwear": ["streetwear", "urban"],
    "traditional": ["traditional", "ethnic", "festive"],
}

COLOR_PALETTE = {
    "black": (30, 30, 30),
    "white": (230, 230, 230),
    "blue": (60, 90, 180),
    "red": (180, 50, 50),
    "green": (70, 140, 80),
    "yellow": (220, 190, 50),
    "pink": (220, 140, 170),
    "brown": (120, 80, 50),
    "grey": (140, 140, 140),
    "beige": (205, 190, 150),
}

VISION_SYSTEM_PROMPT = """
You are a fashion wardrobe classifier for ClosetMind.
Analyze exactly one clothing item image and return strict JSON with:
- clothing_type: one of shirt, pants, dress, shoes, jacket, accessory
- primary_color: a simple lowercase color name for the garment itself, not the background
- style_tags: a list of 1 to 3 styles chosen from casual, formal, party, sporty, streetwear, traditional
- label: short human-readable label like "Black Jeans" or "White Sneakers"
- confidence: decimal number between 0 and 1
Important rules:
- If the garment is a lower-body item like jeans, trousers, joggers, cargos, shorts, or skirt, classify it as pants.
- Ignore walls, bedsheets, mirrors, hangers, and white backgrounds.
- Focus on the main garment silhouette and visible length.
"""

VISION_USER_PROMPT = """
Classify this wardrobe image. Return only valid JSON.
"""

VISION_CROP_USER_PROMPT = """
This is a cropped garment-only region from a wardrobe image.
Classify the garment carefully using its silhouette and visible length.
Return only valid JSON.
"""


def _closest_color(rgb: tuple[int, int, int]) -> str:
    def distance(target: tuple[int, int, int]) -> float:
        return sum((rgb[idx] - target[idx]) ** 2 for idx in range(3))

    return min(COLOR_PALETTE, key=lambda name: distance(COLOR_PALETTE[name]))


def _normalize_styles(raw_styles: Any) -> list[str]:
    if isinstance(raw_styles, str):
        candidate_styles = [style.strip().lower() for style in raw_styles.split(",") if style.strip()]
    elif isinstance(raw_styles, list):
        candidate_styles = [str(style).strip().lower() for style in raw_styles if str(style).strip()]
    else:
        candidate_styles = []

    normalized = []
    for style in candidate_styles:
        for canonical, keywords in STYLE_KEYWORDS.items():
            if style == canonical or style in keywords or canonical in style:
                if canonical not in normalized:
                    normalized.append(canonical)
                break
    return normalized[:3] or ["casual"]


def _corner_background(image: Image.Image) -> tuple[int, int, int]:
    width, height = image.size
    samples = [
        image.getpixel((0, 0)),
        image.getpixel((width - 1, 0)),
        image.getpixel((0, height - 1)),
        image.getpixel((width - 1, height - 1)),
    ]
    return tuple(sum(sample[idx] for sample in samples) // len(samples) for idx in range(3))


def _pixel_distance(pixel: tuple[int, int, int], ref: tuple[int, int, int]) -> int:
    return sum(abs(pixel[idx] - ref[idx]) for idx in range(3))


def _extract_foreground(image: Image.Image) -> tuple[list[tuple[int, int, int]], tuple[int, int, int, int] | None, Image.Image]:
    base = image.convert("RGB")
    resized = base.resize((180, 180))
    width, height = resized.size
    background = _corner_background(resized)

    foreground_pixels: list[tuple[int, int, int]] = []
    xs: list[int] = []
    ys: list[int] = []

    for y in range(height):
        for x in range(width):
            pixel = resized.getpixel((x, y))
            if _pixel_distance(pixel, background) > 55:
                foreground_pixels.append(pixel)
                xs.append(x)
                ys.append(y)

    if not foreground_pixels:
        return list(resized.getdata()), None, resized

    left, top, right, bottom = min(xs), min(ys), max(xs), max(ys)
    padding_x = max(4, int((right - left) * 0.08))
    padding_y = max(4, int((bottom - top) * 0.08))
    crop_box = (
        max(0, left - padding_x),
        max(0, top - padding_y),
        min(width, right + padding_x),
        min(height, bottom + padding_y),
    )
    cropped = resized.crop(crop_box)
    return foreground_pixels, (left, top, right, bottom), cropped


def _infer_type_from_shape(image_size: tuple[int, int], bbox: tuple[int, int, int, int] | None) -> tuple[str, float]:
    if bbox is None:
        return "shirt", 0.35

    image_width, image_height = image_size
    left, top, right, bottom = bbox
    width = max(1, right - left)
    height = max(1, bottom - top)
    ratio = height / width
    coverage = (width * height) / float(image_width * image_height)

    if ratio >= 1.55 and coverage >= 0.16:
        return "pants", 0.82
    if ratio >= 1.35 and coverage >= 0.34:
        return "dress", 0.7
    if ratio <= 0.78 and coverage <= 0.18:
        return "shoes", 0.78
    if coverage <= 0.1:
        return "accessory", 0.72
    if ratio >= 0.95 and coverage >= 0.2:
        return "shirt", 0.62
    return "shirt", 0.45


def _normalize_type(raw_type: Any) -> str:
    value = str(raw_type or "").strip().lower()
    if value in VALID_TYPES:
        return value
    alias_map = {
        "top": "shirt",
        "tee": "shirt",
        "tshirt": "shirt",
        "blouse": "shirt",
        "kurta": "shirt",
        "jeans": "pants",
        "trousers": "pants",
        "joggers": "pants",
        "cargo": "pants",
        "skirt": "pants",
        "boots": "shoes",
        "sneakers": "shoes",
        "loafers": "shoes",
    }
    return alias_map.get(value, "shirt")


def _normalize_confidence(raw_confidence: Any) -> float:
    try:
        confidence = float(raw_confidence)
    except (TypeError, ValueError):
        return 0.5
    return max(0.0, min(1.0, confidence))


def _vision_vote(client: GeminiClient, original: Image.Image, crop: Image.Image) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    full_result = client.analyze_pil_json(original, VISION_SYSTEM_PROMPT, VISION_USER_PROMPT)
    crop_result = client.analyze_pil_json(crop, VISION_SYSTEM_PROMPT, VISION_CROP_USER_PROMPT)
    return full_result, crop_result


def _extract_color_from_foreground(foreground_pixels: list[tuple[int, int, int]]) -> str:
    dominant = Counter(foreground_pixels).most_common(1)[0][0]
    return _closest_color(dominant)


def _choose_type(full_result: dict[str, Any] | None, crop_result: dict[str, Any] | None, shape_type: str, shape_confidence: float) -> str:
    candidates: list[tuple[str, float]] = []
    for result, weight in ((full_result, 1.0), (crop_result, 1.15)):
        if not result:
            continue
        result_type = _normalize_type(result.get("clothing_type"))
        confidence = _normalize_confidence(result.get("confidence")) * weight
        candidates.append((result_type, confidence))

    score_map: dict[str, float] = {shape_type: shape_confidence}
    for result_type, confidence in candidates:
        score_map[result_type] = score_map.get(result_type, 0.0) + confidence

    if shape_type == "pants":
        score_map["pants"] = score_map.get("pants", 0.0) + 0.22
        score_map["shirt"] = score_map.get("shirt", 0.0) - 0.18
    if shape_type == "shoes":
        score_map["shoes"] = score_map.get("shoes", 0.0) + 0.18

    return max(score_map.items(), key=lambda item: item[1])[0]


def classify_image(image_path: str) -> dict[str, str]:
    with Image.open(Path(image_path)) as image:
        rgb = image.convert("RGB")
        foreground_pixels, bbox, crop = _extract_foreground(rgb)
        heuristic_color = _extract_color_from_foreground(foreground_pixels)
        shape_type, shape_confidence = _infer_type_from_shape((180, 180), bbox)

        client = GeminiClient()
        full_result, crop_result = _vision_vote(client, rgb.resize((768, 768)), crop.resize((512, 512)))

    clothing_type = _choose_type(full_result, crop_result, shape_type, shape_confidence)

    vision_color = None
    for result in (crop_result, full_result):
        if not result:
            continue
        candidate_color = str(result.get("primary_color", "")).strip().lower()
        if candidate_color in COLOR_PALETTE:
            vision_color = candidate_color
            break
    color = vision_color or heuristic_color

    style_source = crop_result or full_result or {}
    style_tags = _normalize_styles(style_source.get("style_tags"))

    label = ""
    for result in (crop_result, full_result):
        if result and str(result.get("label", "")).strip():
            label = str(result["label"]).strip()
            break
    if not label:
        label = f"{color.title()} {clothing_type.title()}"

    return {
        "clothing_type": clothing_type,
        "color": color,
        "style": ", ".join(style_tags),
        "label": label,
    }
