import json
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw

from backend.agents.gemini_client import GeminiClient


PROFILE_SYSTEM_PROMPT = """
You are an advanced personal color analysis assistant for ClosetMind.
Analyze the portrait and return strict JSON with:
- undertone: warm, cool, or neutral
- season: one of Light Spring, Bright Spring, Soft Autumn, Deep Autumn, Light Summer, Soft Summer, Cool Winter, Deep Winter
- contrast_level: low, medium, or high
- best_colors: list of 6 flattering clothing colors
- avoid_colors: list of 4 less flattering clothing colors
- recommended_neutrals: list of 4 neutrals
- accent_colors: list of 4 accent colors
- metals: list of 2 flattering jewelry metals
- style_guidance: 1 short sentence about what clothing shades usually flatter this person
Focus only on wearable color advice.
Ignore background and clothing in the image.
Return only valid JSON.
"""


SEASON_RULES = {
    "Light Spring": {
        "best_colors": ["peach", "warm ivory", "light coral", "aqua", "soft mint", "warm sky blue"],
        "avoid_colors": ["charcoal", "icy grey", "black", "deep burgundy"],
        "recommended_neutrals": ["warm ivory", "oatmeal", "soft camel", "light taupe"],
        "accent_colors": ["coral", "aqua", "butter yellow", "fresh peach"],
        "metals": ["gold", "rose gold"],
        "style_guidance": "Clear warm shades and softly bright pastels will usually make your complexion look fresher.",
    },
    "Bright Spring": {
        "best_colors": ["turquoise", "warm pink", "clear coral", "leaf green", "bright teal", "warm navy"],
        "avoid_colors": ["dusty mauve", "muddy olive", "ashy grey", "cool taupe"],
        "recommended_neutrals": ["warm navy", "cream", "stone", "light camel"],
        "accent_colors": ["turquoise", "coral", "lime", "clear tomato red"],
        "metals": ["gold", "rose gold"],
        "style_guidance": "Crisp energetic colors with warmth tend to suit you better than muted or dusty tones.",
    },
    "Soft Autumn": {
        "best_colors": ["olive", "moss", "terracotta", "camel", "sage", "soft teal"],
        "avoid_colors": ["optic white", "icy lavender", "neon pink", "blue-based red"],
        "recommended_neutrals": ["camel", "warm beige", "olive brown", "soft chocolate"],
        "accent_colors": ["terracotta", "sage", "dusty teal", "muted mustard"],
        "metals": ["gold", "bronze"],
        "style_guidance": "Muted earthy shades and warm softened colors usually look harmonious on you.",
    },
    "Deep Autumn": {
        "best_colors": ["forest green", "aubergine", "rust", "deep teal", "espresso", "warm burgundy"],
        "avoid_colors": ["icy blue", "cool pastel pink", "bright white", "silver grey"],
        "recommended_neutrals": ["espresso", "warm charcoal", "olive brown", "dark camel"],
        "accent_colors": ["rust", "deep teal", "aubergine", "burnt orange"],
        "metals": ["gold", "bronze"],
        "style_guidance": "Rich deep earthy shades tend to give you the strongest and most flattering contrast.",
    },
    "Light Summer": {
        "best_colors": ["powder blue", "soft rose", "cool mint", "lavender", "soft denim", "cool aqua"],
        "avoid_colors": ["mustard", "orange", "harsh black", "warm camel"],
        "recommended_neutrals": ["soft white", "dove grey", "cool taupe", "misty navy"],
        "accent_colors": ["lavender", "powder blue", "rose pink", "soft aqua"],
        "metals": ["silver", "white gold"],
        "style_guidance": "Light cool shades and soft blended colors usually flatter you more than strong warm tones.",
    },
    "Soft Summer": {
        "best_colors": ["dusty rose", "slate blue", "soft plum", "sage blue", "mauve", "smoky teal"],
        "avoid_colors": ["neon orange", "warm mustard", "bright yellow", "jet black"],
        "recommended_neutrals": ["mushroom", "soft navy", "taupe grey", "rose beige"],
        "accent_colors": ["dusty rose", "mauve", "smoky teal", "soft plum"],
        "metals": ["silver", "white gold"],
        "style_guidance": "Muted cool shades with softness usually work better than very bright or overly warm colors.",
    },
    "Cool Winter": {
        "best_colors": ["cobalt", "fuchsia", "emerald", "icy pink", "cool red", "true navy"],
        "avoid_colors": ["camel", "mustard", "warm beige", "olive"],
        "recommended_neutrals": ["true navy", "cool charcoal", "black", "crisp white"],
        "accent_colors": ["cobalt", "emerald", "fuchsia", "icy pink"],
        "metals": ["silver", "white gold"],
        "style_guidance": "Cool high-clarity shades and strong contrast usually make your features stand out beautifully.",
    },
    "Deep Winter": {
        "best_colors": ["black cherry", "ink navy", "emerald", "cool burgundy", "pine", "magenta"],
        "avoid_colors": ["dusty beige", "warm orange", "muddy brown", "soft mustard"],
        "recommended_neutrals": ["black", "ink navy", "cool charcoal", "crisp white"],
        "accent_colors": ["emerald", "magenta", "pine", "black cherry"],
        "metals": ["silver", "gunmetal"],
        "style_guidance": "Deep cool jewel tones and strong dark neutrals tend to give you the most impact.",
    },
}


def _median_rgb(values: list[tuple[int, int, int]]) -> tuple[int, int, int]:
    return (
        int(median(pixel[0] for pixel in values)),
        int(median(pixel[1] for pixel in values)),
        int(median(pixel[2] for pixel in values)),
    )


def _extract_skin_region(image: Image.Image) -> list[tuple[int, int, int]]:
    rgb = image.convert("RGB").resize((220, 220))
    mask = Image.new("L", rgb.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((58, 38, 162, 168), fill=255)

    ycbcr = rgb.convert("YCbCr")
    skin_pixels: list[tuple[int, int, int]] = []
    for y in range(rgb.height):
        for x in range(rgb.width):
            if mask.getpixel((x, y)) == 0:
                continue
            r, g, b = rgb.getpixel((x, y))
            yv, cb, cr = ycbcr.getpixel((x, y))
            if 75 <= cb <= 135 and 128 <= cr <= 180 and yv > 45:
                skin_pixels.append((r, g, b))

    return skin_pixels or list(rgb.crop((75, 55, 145, 145)).getdata())


def _heuristic_palette(image_path: str) -> dict:
    with Image.open(Path(image_path)) as image:
        skin_pixels = _extract_skin_region(image)

    r, g, b = _median_rgb(skin_pixels)
    warmth_score = (r - b) + ((r + g) / 2 - b) * 0.4
    brightness = (r + g + b) / 3
    contrast = max(abs(r - g), abs(r - b), abs(g - b))

    undertone = "warm" if warmth_score > 18 else "cool" if warmth_score < -10 else "neutral"
    contrast_level = "high" if contrast > 55 else "medium" if contrast > 28 else "low"

    if undertone == "warm":
        season = "Deep Autumn" if brightness < 118 else "Soft Autumn" if contrast_level != "high" else "Bright Spring"
    elif undertone == "cool":
        season = "Deep Winter" if brightness < 120 else "Soft Summer" if contrast_level == "low" else "Cool Winter"
    else:
        season = "Soft Summer" if contrast_level == "low" else "Light Spring" if brightness > 160 else "Soft Autumn"

    rule = SEASON_RULES[season]
    return {
        "undertone": undertone,
        "season": season,
        "contrast_level": contrast_level,
        "best_colors": rule["best_colors"],
        "avoid_colors": rule["avoid_colors"],
        "recommended_neutrals": rule["recommended_neutrals"],
        "accent_colors": rule["accent_colors"],
        "metals": rule["metals"],
        "style_guidance": rule["style_guidance"],
    }


def _coerce_profile_result(result: dict | None) -> dict | None:
    if not result:
        return None
    season = str(result.get("season", "")).strip()
    if season not in SEASON_RULES:
        return None
    return {
        "undertone": str(result.get("undertone", "neutral")).lower(),
        "season": season,
        "contrast_level": str(result.get("contrast_level", "medium")).lower(),
        "best_colors": [str(value).strip().lower() for value in result.get("best_colors", [])[:6]],
        "avoid_colors": [str(value).strip().lower() for value in result.get("avoid_colors", [])[:4]],
        "recommended_neutrals": [str(value).strip().lower() for value in result.get("recommended_neutrals", [])[:4]],
        "accent_colors": [str(value).strip().lower() for value in result.get("accent_colors", [])[:4]],
        "metals": [str(value).strip().lower() for value in result.get("metals", [])[:2]],
        "style_guidance": str(result.get("style_guidance", "")).strip(),
    }


def analyze_profile_photo(image_path: str) -> dict:
    client = GeminiClient()
    vision_result = _coerce_profile_result(
        client.analyze_image_json(image_path, PROFILE_SYSTEM_PROMPT, "Analyze this portrait for personal color palette suitability.")
    )
    if vision_result:
        rule = SEASON_RULES[vision_result["season"]]
        return {
            "undertone": vision_result["undertone"] or "neutral",
            "season": vision_result["season"],
            "contrast_level": vision_result["contrast_level"] or "medium",
            "best_colors": vision_result["best_colors"] or rule["best_colors"],
            "avoid_colors": vision_result["avoid_colors"] or rule["avoid_colors"],
            "recommended_neutrals": vision_result["recommended_neutrals"] or rule["recommended_neutrals"],
            "accent_colors": vision_result["accent_colors"] or rule["accent_colors"],
            "metals": vision_result["metals"] or rule["metals"],
            "style_guidance": vision_result["style_guidance"] or rule["style_guidance"],
        }
    return _heuristic_palette(image_path)


def derive_profile_insights(undertone: str, season: str, contrast_level: str, best_colors: list[str], avoid_colors: list[str]) -> dict:
    rule = SEASON_RULES.get(season, SEASON_RULES["Soft Autumn"])
    return {
        "undertone": undertone or "neutral",
        "season": season or "Soft Autumn",
        "contrast_level": contrast_level or "medium",
        "best_colors": best_colors or rule["best_colors"],
        "avoid_colors": avoid_colors or rule["avoid_colors"],
        "recommended_neutrals": rule["recommended_neutrals"],
        "accent_colors": rule["accent_colors"],
        "metals": rule["metals"],
        "style_guidance": rule["style_guidance"],
    }


def serialize_color_list(values: list[str]) -> str:
    return json.dumps([value.strip().lower() for value in values if str(value).strip()])
