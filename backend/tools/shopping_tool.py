from urllib.parse import quote_plus

import requests

from backend.config import settings


def build_shopping_links(item_name: str, budget_note: str = "under Rs 2000") -> dict[str, str]:
    search_query = f"{item_name} {budget_note}"
    encoded_query = quote_plus(search_query)
    slug = item_name.lower().replace(" ", "-")
    return {
        "search_query": search_query,
        "amazon_link": f"https://www.amazon.in/s?k={encoded_query}",
        "myntra_link": f"https://www.myntra.com/{quote_plus(slug)}",
        "ajio_link": f"https://www.ajio.com/search/?text={encoded_query}",
    }


def fetch_live_product_suggestions(item_name: str, budget_note: str = "under Rs 2500", limit: int = 5) -> list[dict]:
    if not settings.serpapi_api_key:
        return []

    try:
        response = requests.get(
            "https://serpapi.com/search.json",
            params={
                "engine": "google_shopping",
                "q": f"{item_name} {budget_note}",
                "gl": "in",
                "hl": "en",
                "api_key": settings.serpapi_api_key,
            },
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
    except Exception:
        return []

    suggestions = []
    for product in payload.get("shopping_results", [])[:limit]:
        suggestions.append(
            {
                "title": product.get("title", item_name),
                "product_url": product.get("link") or product.get("product_link") or "",
                "source": product.get("source", ""),
                "price": product.get("price", ""),
                "rating": str(product.get("rating")) if product.get("rating") else None,
                "review_count": str(product.get("reviews")) if product.get("reviews") else None,
                "description": product.get("snippet") or product.get("extensions", [""])[0] if product.get("extensions") else "",
                "thumbnail_url": product.get("thumbnail"),
            }
        )

    return [item for item in suggestions if item.get("product_url")]
