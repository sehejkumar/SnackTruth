import requests
import re
from typing import Optional, List, Dict, Any
import threading

# External services
WIKIDATA_SEARCH_URL = "https://www.wikidata.org/w/api.php"
WIKIDATA_ENTITY_URL = "https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
COMMONS_FILEPATH_URL = "https://commons.wikimedia.org/wiki/Special:FilePath/{filename}?width=640"
WIKIPEDIA_SUMMARY_URL = "https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
OFF_SEARCH_URL = "https://search.openfoodfacts.org/search"

DEFAULT_HEADERS = {
    "User-Agent": "SnackTruth - Backend - Version 1.0 - https://snacktruth.app",
    "Accept": "application/json",
}

_thread_local = threading.local()


def _get_session() -> requests.Session:
    """Thread-local requests session with connection pooling."""
    s = getattr(_thread_local, "session", None)
    if s is None:
        s = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=32, pool_maxsize=32)
        s.mount("http://", adapter)
        s.mount("https://", adapter)
        s.headers.update(DEFAULT_HEADERS)
        _thread_local.session = s
    return s


def _strip_parentheses(text: str) -> str:
    return re.sub(r"\s*\([^\)]*\)", "", text).strip()


def clean_name_for_search(text: str) -> str:
    """Clean food names for optimal search: remove duplicates, punctuation, normalize."""
    if not text:
        return ""

    # Convert to lowercase for processing
    cleaned = text.lower()

    # Remove common punctuation and separators
    cleaned = re.sub(r'[(),;|\\/-]', ' ', cleaned)

    # Split into words and remove duplicates while preserving order
    words = cleaned.split()
    seen = set()
    unique_words = []
    for word in words:
        word = word.strip()
        if word and word not in seen:
            seen.add(word)
            unique_words.append(word)

    # Rejoin and title case
    result = ' '.join(unique_words)
    return result.title() if result else ""


# --------------------
# Brand/Ingredient images (Wikidata/Wikipedia)
# --------------------

def _search_wikidata_qid(name: str, type_hint: Optional[str] = None) -> Optional[str]:
    try:
        params = {
            "action": "wbsearchentities",
            "search": name,
            "language": "en",
            "format": "json",
            "type": "item",
            "limit": 1,
        }
        r = _get_session().get(WIKIDATA_SEARCH_URL, params=params, timeout=10)
        r.raise_for_status()
        js = r.json()
        hits = js.get("search", [])
        return hits[0].get("id") if hits else None
    except Exception:
        return None


def _fetch_commons_image_from_qid(qid: str) -> Optional[str]:
    try:
        r = _get_session().get(WIKIDATA_ENTITY_URL.format(qid=qid), timeout=10)
        r.raise_for_status()
        data = r.json()
        ent = (data.get("entities", {}) or {}).get(qid)
        if not ent:
            return None
        p18 = (ent.get("claims", {}) or {}).get("P18")
        if not p18:
            return None
        mainsnak = p18[0].get("mainsnak", {})
        value = (mainsnak.get("datavalue", {}) or {}).get("value")
        if not value:
            return None
        filename = str(value)
        return COMMONS_FILEPATH_URL.format(filename=filename)
    except Exception:
        return None


def _fetch_wikipedia_thumb(title: str) -> Optional[str]:
    try:
        url = WIKIPEDIA_SUMMARY_URL.format(title=title.replace(" ", "%20"))
        r = _get_session().get(url, timeout=10)
        if r.status_code != 200:
            return None
        js = r.json()
        return (js.get("thumbnail") or {}).get("source")
    except Exception:
        return None


def get_best_image(name: str, entity_type: str) -> Optional[str]:
    """Find an image for a brand/ingredient using Wikidata (P18) then Wikipedia as fallback."""
    qid = _search_wikidata_qid(name, type_hint=entity_type)
    if qid:
        url = _fetch_commons_image_from_qid(qid)
        if url:
            return url
    return _fetch_wikipedia_thumb(name)


# --------------------
# Food images (OpenFoodFacts Search API)
# --------------------


def _build_off_query(name: str, brand_name: Optional[str], logger=None) -> List[str]:
    """Build optimized queries for OFF search API using cleaned food names."""
    cleaned = clean_name_for_search(name)
    if logger:
        logger.debug("_build_off_query input: name='%s' cleaned='%s'", name, cleaned)

    queries: List[str] = []

    # Primary query: use the cleaned name for best search results
    if cleaned:
        queries.append(cleaned)
        if logger:
            logger.debug("_build_off_query using cleaned name query: '%s'", cleaned)

        # Fallback: use first significant word if name is complex
        parts = cleaned.split()
        if len(parts) > 1 and parts and len(parts[0]) > 3:
            first_word_query = parts[0]
            queries.append(first_word_query)
            if logger:
                logger.debug("_build_off_query added first word fallback: '%s'", first_word_query)

    # Last resort: original name if cleaning didn't work
    elif name:
        queries.append(name)
        if logger:
            logger.debug("_build_off_query using original name fallback: '%s'", name)

    if logger:
        logger.debug("_build_off_query final queries: %s", queries)
    return queries


def _off_search_first_image(query: str, logger=None) -> Optional[str]:
    """Query OFF search API and return the first available front image url.
    Falls back to generic image_url if needed."""

    if logger:
        logger.debug("_off_search_first_image querying OFF API for '%s'", query)

    params = {
        "q": query + " countries_tags:\"en:united-states\"",
        "langs": "en",
        "nocache": 1,
        "boost_phrase": "true",
        "page_size": 12,
        "page": 1,
        "fields": ",".join([
            "product_name",
            "brands",
            "image_front_url",
            "image_url",
            "_score",
        ]),
    }
    try:
        r = _get_session().get(OFF_SEARCH_URL, params=params, timeout=12)
        r.raise_for_status()
        data = r.json() or {}
        if logger:
            logger.debug("_off_search_first_image query '%s' returned %d hits", query, len(data.get("hits", [])))
    except Exception as e:
        if logger:
            logger.debug("_off_search_first_image query '%s' failed: %s", query, str(e))
        return None

    # The OFF search API returns a 'hits' array
    hits = data.get("hits") or []
    if not isinstance(hits, list):
        hits = []

    if logger and hits:
        logger.debug("_off_search_first_image query '%s' top result: product='%s' brands='%s' has_front=%s has_generic=%s",
                    query,
                    hits[0].get("product_name", "N/A"),
                    hits[0].get("brands", "N/A"),
                    bool(hits[0].get("image_front_url")),
                    bool(hits[0].get("image_url")))

    for hit in hits:
        url = hit.get("image_front_url") or hit.get("image_url")
        if url:
            if logger:
                logger.debug("_off_search_first_image query '%s' found image: %s", query, url)
            return url

    if logger:
        logger.debug("_off_search_first_image query '%s' found no images in %d hits", query, len(hits))
    return None


def get_best_food_image(name: str, brand_name: Optional[str], logger=None) -> Optional[str]:
    """Main entry for food image fetching using OFF search API with smart queries."""
    if logger:
        logger.debug("")
        logger.debug("--- BUILDING QUERIES FOR '%s' ---", name)

    queries = _build_off_query(name, brand_name, logger=logger)
    if logger:
        logger.debug("get_best_food_image for '%s' (brand: %s) trying %d queries: %s",
                    name, brand_name or "None", len(queries), queries)
        logger.debug("")
        logger.debug("--- SEARCHING QUERIES ---")

    for q in queries:
        if logger:
            logger.debug("")
            logger.debug("--- TRYING QUERY: '%s' ---", q)
        url = _off_search_first_image(q, logger=logger)
        if url:
            if logger:
                logger.debug("get_best_food_image query '%s' succeeded with image: %s", q, url)
                logger.debug("--- QUERY SUCCESS ---")
            return url

    if logger:
        logger.debug("")
        logger.debug("--- ALL QUERIES FAILED FOR '%s' ---", name)
    return None
