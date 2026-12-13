"""
NEXUS AI v4.0 — Tool 03: Multi-Engine Web Search & Free Live Weather
Upgraded with OpenUltron (`server/ultron_brain.py`) concurrent search backend racing
(yandex, yahoo, google, bing, auto) + news + Open-Meteo live weather lookup.
"""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout, as_completed
import json
import logging
from typing import Any, Dict, List
from langchain_core.tools import tool

logger = logging.getLogger("nexus.tool.web_search")

MAX_RESULTS: int = 10
SEARCH_TIMEOUT: int = 12
_SEARCH_ENGINES = ("yandex", "yahoo", "google", "bing", "auto")

_WMO_CODES: Dict[int, str] = {
    0: "clear",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "fog",
    51: "light drizzle",
    53: "drizzle",
    55: "heavy drizzle",
    61: "light rain",
    63: "rain",
    65: "heavy rain",
    71: "light snow",
    73: "snow",
    75: "heavy snow",
    80: "rain showers",
    81: "rain showers",
    82: "violent rain showers",
    95: "thunderstorm",
    96: "thunderstorm with hail",
    99: "thunderstorm with hail",
}


def get_weather(location: str) -> Dict[str, Any]:
    """Fetch live weather and 2-day forecast from Open-Meteo (zero API key required)."""
    import httpx

    place_q = str(location or "").strip()[:100]
    if not place_q:
        return {"success": False, "error": "No location provided"}
    try:
        geo = httpx.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": place_q, "count": 1, "language": "en"},
            timeout=5.0,
        ).json()
        if not geo.get("results"):
            return {"success": False, "error": f"Place not found: {place_q}"}
        place = geo["results"][0]
        wx = httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m",
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
                "timezone": "auto",
                "forecast_days": 2,
            },
            timeout=5.0,
        ).json()
    except Exception as exc:
        logger.warning("get_weather failed for '%s': %s", place_q, exc)
        return {"success": False, "error": f"{type(exc).__name__}: {exc}"}
    cur, day = wx.get("current", {}), wx.get("daily", {})
    place_label = f"{place.get('name')}, {place.get('admin1', '')}, {place.get('country', '')}".replace(", ,", ",")
    return {
        "place": place_label.strip(", "),
        "now": {
            "temp_c": cur.get("temperature_2m"),
            "feels_like_c": cur.get("apparent_temperature"),
            "humidity_pct": cur.get("relative_humidity_2m"),
            "wind_kmh": cur.get("wind_speed_10m"),
            "sky": _WMO_CODES.get(cur.get("weather_code"), "unknown"),
        },
        "today": {
            "max_c": (day.get("temperature_2m_max") or [None])[0],
            "min_c": (day.get("temperature_2m_min") or [None])[0],
            "rain_chance_pct": (day.get("precipitation_probability_max") or [None])[0],
        },
        "tomorrow": {
            "max_c": (day.get("temperature_2m_max") or [None, None])[1],
            "min_c": (day.get("temperature_2m_min") or [None, None])[1],
            "sky": _WMO_CODES.get((day.get("weather_code") or [None, None])[1], "unknown"),
        },
    }


def _race_ddgs_text(query: str, max_results: int) -> List[Dict[str, str]]:
    """Query multiple search backends concurrently and return the first non-empty hit list."""
    from ddgs import DDGS

    def _run_backend(backend: str):
        return list(DDGS().text(query, max_results=max_results, backend=backend))

    pool = ThreadPoolExecutor(max_workers=len(_SEARCH_ENGINES), thread_name_prefix="nexus-ddgs")
    jobs = [pool.submit(_run_backend, be) for be in _SEARCH_ENGINES]
    try:
        for job in as_completed(jobs, timeout=SEARCH_TIMEOUT):
            try:
                hits = job.result()
            except Exception:
                continue
            if hits:
                return [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": (r.get("body") or "")[:400],
                    }
                    for r in hits
                ]
    except FutureTimeout:
        pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return []


@tool
def web_search(
    query: str,
    max_results: int = 5,
    search_type: str = "text",
) -> str:
    """
    Search the web (multi-backend race), check news, or fetch live weather via Open-Meteo.
    
    Use this tool when: The user asks to search the internet, find current news/prices/facts,
    search images, or check live weather/forecast for a city.
    
    Args:
        query: Search query string or city/place name (for search_type="weather").
        max_results: Maximum results to return (1-10).
        search_type: "text" (web search), "image", "news", or "weather".
    
    Returns:
        JSON string with keys: success, result, error, source.
    """
    max_results = min(max(int(max_results or 5), 1), MAX_RESULTS)
    stype = (search_type or "text").strip().lower()

    try:
        if stype == "weather":
            wx = get_weather(query)
            ok = "error" not in wx
            return json.dumps({
                "success": ok,
                "result": wx if ok else None,
                "error": wx.get("error"),
                "source": "open-meteo",
            })

        from ddgs import DDGS

        if stype == "image":
            with DDGS() as ddgs:
                results = list(ddgs.images(query, max_results=max_results))
            if results:
                return json.dumps({
                    "success": True,
                    "result": [{"image": r.get("image", ""), "title": r.get("title", ""), "url": r.get("url", "")} for r in results],
                    "error": None,
                    "source": "duckduckgo",
                })
            return json.dumps({"success": False, "result": None, "error": "No images found.", "source": "duckduckgo"})

        if stype == "news":
            with DDGS() as ddgs:
                results = list(ddgs.news(query, max_results=max_results))
            if results:
                return json.dumps({
                    "success": True,
                    "result": [{"title": r.get("title", ""), "url": r.get("url", ""), "source": r.get("source", ""), "snippet": r.get("body", "")[:300]} for r in results],
                    "error": None,
                    "source": "ddgs-news",
                })
            return json.dumps({"success": False, "result": None, "error": "No news results found.", "source": "ddgs-news"})

        hits = _race_ddgs_text(query, max_results)
        if hits:
            return json.dumps({
                "success": True,
                "result": hits,
                "error": None,
                "source": "multi-engine",
            })
        return json.dumps({"success": False, "result": None, "error": "No search results found.", "source": "multi-engine"})

    except ImportError:
        return json.dumps({
            "success": False, "result": None,
            "error": "ddgs not installed. Install with: pip install ddgs",
            "source": "multi-engine",
        })
    except Exception as e:
        logger.error("web_search error: %s", e, exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}",
            "source": "multi-engine",
        })
