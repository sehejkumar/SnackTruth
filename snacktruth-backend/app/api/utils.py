import html, re
import os
import json
from flask import current_app, abort


DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

_cache = {}

def make_highlights(text: str, terms: list[str], radius: int = 60, max_snippets: int = 2):
    """
    Returns HTML with <mark>…</mark> around matches and short '...context...'
    snippets. Safe for injection into the UI (content is escaped).
    """
    if not text:
        return None
    if not terms:
        return None

    parts = [re.escape(t) for t in terms if t and t.strip()]
    if not parts:
        return None
    pattern = re.compile(r"(" + "|".join(parts) + r")", re.IGNORECASE)


    windows = []
    for m in pattern.finditer(text):
        start = max(0, m.start() - radius)
        end = min(len(text), m.end() + radius)
        windows.append((start, end))
        if len(windows) >= 50:  
            break

    merged = []
    for s, e in sorted(windows):
        if not merged or s > merged[-1][1] + 10:
            merged.append([s, e])
        else:
            merged[-1][1] = max(merged[-1][1], e)

    snippets = []
    for s, e in merged[:max_snippets]:
        chunk = text[s:e]
        chunk = html.escape(chunk)
        chunk = pattern.sub(lambda m: f"<mark>{html.escape(m.group(0))}</mark>", chunk)
        prefix = "..." if s > 0 else ""
        suffix = "..." if e < len(text) else ""
        snippets.append(prefix + chunk + suffix)

    return " &nbsp;".join(snippets) if snippets else None



def load_data(filename: str):
    """
    Loads a JSON file from the /app/data directory with caching.
    This is the FINAL data from your scrapers.
    """
    file_path = os.path.join(DATA_DIR, filename)
    
    try:
        mtime = os.path.getmtime(file_path)
    except FileNotFoundError:
        current_app.logger.error(f"JSON file not found at {file_path}")
        abort(500, description=f"Data file missing: {filename}")

    
    cached = _cache.get(filename)
    if cached and cached["mtime"] == mtime:
        return cached["data"]

    
    current_app.logger.info(f"Loading fresh data from: {file_path}")
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            
            _cache[filename] = {
                "mtime": mtime,
                "data": data
            }
            return data
    except json.JSONDecodeError:
        current_app.logger.error(f"Could not decode JSON from {file_path}")
        abort(500, description=f"Data file corrupt: {filename}")
