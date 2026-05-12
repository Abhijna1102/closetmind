from pathlib import Path

from PIL import Image, ImageFilter, ImageStat

from backend.agents.gemini_client import GeminiClient


PROFILE_VALIDATION_PROMPT = """
You validate profile images for an AI fashion platform.
Return strict JSON with:
- valid: true or false
- code: one of valid, no_face, multiple_faces, animal, blurry, low_quality, object_only, inappropriate, invalid_file
- message: a professional UX-safe message
- confidence: number from 0 to 1
Only judge whether this is a single clear human portrait suitable for skin tone and palette analysis.
Reject animal photos, explicit or vulgar imagery, object-only images, unclear photos, and multi-person photos.
"""

SUPPORTED_CODES = {
    "valid",
    "no_face",
    "multiple_faces",
    "animal",
    "blurry",
    "low_quality",
    "object_only",
    "inappropriate",
    "invalid_file",
}
BLOCKING_CODES = SUPPORTED_CODES - {"valid"}


def _blur_score(image: Image.Image) -> float:
    grayscale = image.convert("L").filter(ImageFilter.FIND_EDGES)
    stat = ImageStat.Stat(grayscale)
    return float(stat.var[0]) if stat.var else 0.0


def _entropy(image: Image.Image) -> float:
    grayscale = image.convert("L")
    histogram = grayscale.histogram()
    total = sum(histogram) or 1
    entropy = 0.0
    for value in histogram:
        if value:
            probability = value / total
            entropy -= probability * __import__("math").log2(probability)
    return entropy


def _normalized_result(code: str, message: str, confidence: float) -> dict:
    normalized_code = code if code in SUPPORTED_CODES else "invalid_file"
    return {
        "valid": normalized_code == "valid",
        "code": normalized_code,
        "message": message,
        "confidence": confidence,
    }


def _heuristic_validate_profile_image(image_path: str) -> dict:
    try:
        with Image.open(Path(image_path)) as image:
            image.verify()
        with Image.open(Path(image_path)) as image:
            width, height = image.size
            blur = _blur_score(image)
            entropy = _entropy(image)
            aspect_ratio = width / max(height, 1)

            if width < 280 or height < 280:
                return _normalized_result(
                    "low_quality",
                    "Please upload a higher resolution portrait image.",
                    0.88,
                )
            if aspect_ratio > 2.1 or aspect_ratio < 0.45:
                return _normalized_result(
                    "object_only",
                    "Please upload a clear portrait image with one visible face.",
                    0.72,
                )
            if blur < 12:
                return _normalized_result(
                    "blurry",
                    "Please upload a clear portrait image.",
                    0.8,
                )
            if entropy < 3.2:
                return _normalized_result(
                    "low_quality",
                    "The uploaded image looks too flat or unclear for color analysis. Please use a better portrait.",
                    0.7,
                )
    except Exception:
        return _normalized_result(
            "invalid_file",
            "Unsupported image file. Please upload a valid JPG or PNG portrait.",
            0.96,
        )

    return _normalized_result("valid", "Image validated successfully.", 0.56)


def validate_profile_image(image_path: str) -> dict:
    client = GeminiClient()
    result = client.analyze_image_json(
        image_path,
        PROFILE_VALIDATION_PROMPT,
        "Check whether this image is suitable for color palette analysis.",
    )
    if result and str(result.get("code", "")).strip():
        code = str(result.get("code", "valid")).strip().lower()
        message = str(result.get("message", "Image validated successfully.")).strip()
        confidence = float(result.get("confidence", 0.75) or 0.75)
        if code in SUPPORTED_CODES:
            normalized = _normalized_result(code, message, confidence)
            if code in BLOCKING_CODES:
                normalized["valid"] = False
            return normalized
    return _heuristic_validate_profile_image(image_path)
