'''
Brand builder script with fuzzy matching, normalization, and Wikipedia redirect resolution.

- Uses Wikipedia redirects (action=query&titles=...&redirects=1) to detect canonical pages like:
    "Nestle USA" -> redirect -> "Nestlé"
- Always preserves raw brand names as aliases (even when no wiki page exists).
- Uses thefuzz for fuzzy linking across variants.
'''
import requests
from bs4 import BeautifulSoup
import json
import time
import os
import re
from urllib.parse import urlparse, quote
import unicodedata

from thefuzz import fuzz, process

# Wikipedia endpoints
WIKI_API_URL = "https://en.wikipedia.org/api/rest_v1/page/summary/"
WIKI_HTML_URL = "https://en.wikipedia.org/wiki/"
WIKI_SEARCH_URL = "https://en.wikipedia.org/w/api.php"

# Config
FUZZ_THRESHOLD = 82
SLEEP_BETWEEN_REQUESTS = 0.2
USER_AGENT = "FoodDataScraper/1.0 (brand-resolver)"

# ---------- Normalization utilities ----------
def normalize_unicode(text):
    if not text:
        return ""
    text = unicodedata.normalize('NFKD', text)
    return text.encode('ascii', 'ignore').decode('ascii', 'ignore')

def normalize_name(name):
    """Normalize brand names for matching:
       - strip accents, lower
       - remove punctuation
       - drop corporate & geographic suffix tokens
       - collapse whitespace
    """
    if not name:
        return ""
    s = normalize_unicode(name).lower().strip()
    # remove trademark symbols if present
    s = re.sub(r'[\u2122\u00AE]', '', s)
    # split off slash suffixes
    s = s.split('/')[0].strip()
    # replace punctuation with space
    s = re.sub(r'[^a-z0-9\s]', ' ', s)
    # remove token suffixes that are non-essential
    suffixes = [
        'inc','incorporated','llc','ltd','corp','corporation','company','limited','co',
        'usa','u s a','u s','us','uk','u k','canada','ca','gmbh','s a','sa'
    ]
    tokens = [t for t in s.split() if t not in suffixes]
    s = ' '.join(tokens)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def getCleanBrandName(name):
    """Return a simple cleaned fallback canonical name (removes common suffixes)."""
    name = name.split('/')[0].strip()
    suffixes = ['Inc', 'LLC', 'Ltd', 'Corp', 'Corporation', 'Company', 'Limited', 'USA', 'S.A.', 'Co']
    suffixRegex = r'(\s*,)?\s*(' + '|'.join([re.escape(s) for s in suffixes]) + r')\.?$'
    cleanedName = re.sub(suffixRegex, '', name, flags=re.IGNORECASE).strip()
    return cleanedName if cleanedName else name

# ---------- Wikipedia redirect resolver ----------
def resolve_wikipedia_redirect(raw_name):
    """Try to resolve raw_name directly against Wikipedia titles with redirects enabled.
       Returns canonical page title if found, else None.
       Uses action=query&titles=...&redirects=1 to let Wikipedia normalize/redirect.
    """
    if not raw_name:
        return None

    params = {
        'action': 'query',
        'titles': raw_name,
        'redirects': 1,
        'format': 'json'
    }
    headers = {'User-Agent': USER_AGENT}
    try:
        resp = requests.get(WIKI_SEARCH_URL, params=params, headers=headers, timeout=5)
        data = resp.json()
        # If pages returned and page exists, get its title
        pages = data.get('query', {}).get('pages', {})
        for pageid, pagedata in pages.items():
            if pagedata.get('missing') or pagedata.get('invalid'):
                return None
            title = pagedata.get('title')
            if title:
                return title
    except Exception:
        return None
    return None

# ---------- Wikipedia details fetcher (search fallback + redirects) ----------
def getWikiDetails(brandName):
    print(f"  > Resolving wiki for raw: '{brandName}'...")
    headers = {'User-Agent': USER_AGENT}
    details = {
        "logoUrl": None,
        "description": "N/A",
        "website": None,
        "founded": "N/A",
        "headquarters": "N/A",
        "parent": "N/A",
        "products": "N/A"
    }

    # 1) Try direct redirect resolution (best for "Nestle USA" -> "Nestlé")
    canonical_via_redirect = resolve_wikipedia_redirect(brandName)
    if canonical_via_redirect:
        encodedTitle = quote(canonical_via_redirect.replace(' ', '_'))
        details['canonical_name'] = canonical_via_redirect
        # fetch summary via rest API
        try:
            apiUrl = f"{WIKI_API_URL}{encodedTitle}"
            apiResp = requests.get(apiUrl, headers=headers, timeout=5)
            if apiResp.status_code == 200:
                data = apiResp.json()
                if data.get("originalimage"): details['logoUrl'] = data["originalimage"]["source"]
                if data.get("extract"): details['description'] = data["extract"]
        except Exception:
            pass

        # get infobox details from HTML
        try:
            htmlUrl = f"{WIKI_HTML_URL}{encodedTitle}"
            htmlResp = requests.get(htmlUrl, headers=headers, timeout=5)
            if htmlResp.status_code == 200:
                soup = BeautifulSoup(htmlResp.text, 'html.parser')
                wikibox = soup.find('table', class_='infobox')
                if wikibox:
                    for row in wikibox.find_all('tr'):
                        header, data = row.find('th'), row.find('td')
                        if header and data:
                            headerText = header.get_text(strip=True).lower()
                            dataText = data.get_text(strip=True).split('[')[0]
                            if 'industry' in headerText:
                                industry = data.get_text(strip=True).lower()
                                if 'automotive' in industry or 'automobile' in industry:
                                    return None
                            if 'founded' in headerText: details['founded'] = dataText
                            elif 'headquarters' in headerText: details['headquarters'] = dataText
                            elif 'parent' in headerText or 'owner' in headerText: details['parent'] = dataText
                            elif 'products' in headerText: details['products'] = dataText
                            elif 'website' in headerText and data.find('a'): details['website'] = data.find('a')['href']
        except Exception:
            pass

        if not details['logoUrl'] and details['website']:
            try:
                domain = urlparse(details['website']).netloc
                if domain:
                    details['logoUrl'] = f"https://logo.clearbit.com/{domain}"
            except Exception:
                pass

        return details

    # 2) Fallback: search like before (useful when redirect didn't catch it)
    print("    - No direct redirect; falling back to search.")
    cleanedName = getCleanBrandName(brandName)
    searchParams = {"action": "query", "list": "search", "srsearch": cleanedName, "format": "json"}
    correctPageTitle = None
    positiveKeywords = ['company', 'brand', 'food', 'beverage', 'snack', 'foods', 'inc.', 'corporation', 'dairy', 'products', 'retail', 'supermarket']
    negativeKeywords = {'film', 'album', 'person', 'episode', 'character', 'submersible', 'magazine', 'pornographic', 'film awards', 'song'}

    try:
        searchResp = requests.get(WIKI_SEARCH_URL, params=searchParams, headers=headers, timeout=5)
        searchData = searchResp.json()
        for result in searchData.get('query', {}).get('search', [])[:6]:
            title = result.get('title', '')
            snippet = result.get('snippet', '').lower()
            if title.lower().startswith('list of'):
                continue
            if any(neg in snippet for neg in negativeKeywords):
                continue
            if not any(pos in snippet for pos in positiveKeywords):
                continue
            cleanFirstWord = cleanedName.split(' ')[0].lower()
            if cleanFirstWord in title.lower():
                correctPageTitle = title
                break
    except Exception:
        pass

    if not correctPageTitle:
        return None

    details['canonical_name'] = correctPageTitle
    encodedTitle = quote(correctPageTitle.replace(' ', '_'))

    try:
        apiUrl = f"{WIKI_API_URL}{encodedTitle}"
        apiResp = requests.get(apiUrl, headers=headers, timeout=5)
        if apiResp.status_code == 200:
            data = apiResp.json()
            if data.get("originalimage"): details['logoUrl'] = data["originalimage"]["source"]
            if data.get("extract"): details['description'] = data["extract"]
    except Exception:
        pass

    try:
        htmlUrl = f"{WIKI_HTML_URL}{encodedTitle}"
        htmlResp = requests.get(htmlUrl, headers=headers, timeout=5)
        if htmlResp.status_code == 200:
            soup = BeautifulSoup(htmlResp.text, 'html.parser')
            wikibox = soup.find('table', class_='infobox')
            if wikibox:
                for row in wikibox.find_all('tr'):
                    header, data = row.find('th'), row.find('td')
                    if header and data:
                        headerText = header.get_text(strip=True).lower()
                        dataText = data.get_text(strip=True).split('[')[0]
                        if 'industry' in headerText:
                            industry = data.get_text(strip=True).lower()
                            if 'automotive' in industry or 'automobile' in industry:
                                return None
                        if 'founded' in headerText: details['founded'] = dataText
                        elif 'headquarters' in headerText: details['headquarters'] = dataText
                        elif 'parent' in headerText or 'owner' in headerText: details['parent'] = dataText
                        elif 'products' in headerText: details['products'] = dataText
                        elif 'website' in headerText and data.find('a'): details['website'] = data.find('a')['href']
    except Exception:
        pass

    if not details['logoUrl'] and details['website']:
        try:
            domain = urlparse(details['website']).netloc
            if domain:
                details['logoUrl'] = f"https://logo.clearbit.com/{domain}"
        except Exception:
            pass

    return details

# ---------- Helper: scrape socials ----------
def get_social_links(website_url):
    if not website_url:
        return {}

    social_platforms = {
        'social_twitter': 'twitter.com',
        'social_instagram': 'instagram.com',
        'social_facebook': 'facebook.com',
        'social_tiktok': 'tiktok.com',
        'social_youtube': 'youtube.com'
    }
    found_links = {}
    headers = {'User-Agent': USER_AGENT}
    try:
        resp = requests.get(website_url, headers=headers, timeout=7)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, 'html.parser')
        for a in soup.find_all('a', href=True):
            href = a['href'].lower()
            for key, domain in social_platforms.items():
                if domain in href and key not in found_links:
                    found_links[key] = a['href']
    except Exception:
        pass
    return found_links

# ---------- Collect raw brands ----------
def getUniqueBrandName(allFoods, allIngredients):
    uniqueBrands = set()
    for f in allFoods:
        brand = f.get('brand_name')
        if brand and brand != 'Unknown Brand':
            uniqueBrands.add(re.sub(r'[\[\]]', '', brand).strip())
    for ing in allIngredients:
        for b in ing.get('brands', []):
            if b:
                uniqueBrands.add(re.sub(r'[\[\]]', '', b).strip())
    sortedBrands = sorted(uniqueBrands)
    print(f"Found {len(sortedBrands)} total unique raw brands.")
    return sortedBrands

# ---------- Main: two-pass building with fuzzy & redirect resolution ----------
def main():
    scriptDir = os.path.dirname(os.path.abspath(__file__))
    publicDir = os.path.join(scriptDir, '..', 'public')

    FOODS_FILE = 'foods.json'
    INGREDIENTS_FILE = 'ingredients.json'
    BRANDS_FILE = 'brands.json'

    try:
        with open(os.path.join(publicDir, FOODS_FILE), 'r', encoding='utf-8') as f:
            allFoods = json.load(f)
        with open(os.path.join(publicDir, INGREDIENTS_FILE), 'r', encoding='utf-8') as f:
            allIngredients = json.load(f)
    except FileNotFoundError as e:
        print(f"Missing files in public folder: {e}")
        return

    allBrandNames = getUniqueBrandName(allFoods, allIngredients)
    if not allBrandNames:
        print("No brands found.")
        return

    canonical_brands = {}
    raw_name_to_canonical = {}
    normalized_raw_index = {}

    def create_stub_brand(raw_name):
        canonical_name = getCleanBrandName(raw_name)
        if canonical_name not in canonical_brands:
            bid = len(canonical_brands) + 1
            canonical_brands[canonical_name] = {
                "id": bid,
                "name": canonical_name,
                "founded": "Date Founded Not Available",
                "headquarters": "Headquarters Location Not Available",
                "parentCompany": "This company does not have a parent company or information about the parent company not available",
                "productsSold": ["check list of foods"],
                "description": "Manufacturer or Distributor of the linked foods and brands and more",
                "foods": [],
                "harmfulIngredients": set(),
                "aliases": set([canonical_name, raw_name]),
                "media": {"logoPhoto": None, "map": None},
                "website": None,
                "social_twitter": None,
                "social_instagram": None,
                "social_facebook": None,
                "social_tiktok": None,
                "social_youtube": None
            }
        else:
            canonical_brands[canonical_name]['aliases'].add(raw_name)
        raw_name_to_canonical[raw_name] = canonical_name
        normalized_raw_index[normalize_name(raw_name)] = raw_name
        return canonical_name

    print("\n--- Pass 1: Consolidate canonical brands (with redirect resolution) ---")
    for raw in allBrandNames:
        wikiDetails = getWikiDetails(raw)
        time.sleep(SLEEP_BETWEEN_REQUESTS)
        if wikiDetails is None:
            created = create_stub_brand(raw)
            print(f"  - Stub created for '{raw}' as '{created}' (no wiki).")
            continue

        canonical_name = wikiDetails.get('canonical_name')
        if not canonical_name:
            created = create_stub_brand(raw)
            print(f"  - No canonical title returned for '{raw}'; created stub '{created}'.")
            continue

        # map exact raw -> canonical
        raw_name_to_canonical[raw] = canonical_name
        normalized_raw_index[normalize_name(raw)] = raw

        # create or update canonical brand entry
        if canonical_name not in canonical_brands:
            social = get_social_links(wikiDetails.get('website'))
            bid = len(canonical_brands) + 1
            canonical_brands[canonical_name] = {
                "id": bid,
                "name": canonical_name,
                "founded": wikiDetails['founded'] if wikiDetails.get('founded') and wikiDetails['founded'] != "N/A" else "Date Founded Not Available",
                "headquarters": wikiDetails['headquarters'] if wikiDetails.get('headquarters') and wikiDetails['headquarters'] != "N/A" else "Headquarters Location Not Available",
                "parentCompany": wikiDetails['parent'] if wikiDetails.get('parent') and wikiDetails['parent'] != "N/A" else "This company does not have a parent company or information about the parent company not available",
                "productsSold": [p.strip() for p in wikiDetails['products'].split(',')] if wikiDetails.get('products') and wikiDetails['products'] != "N/A" else ["check list of foods"],
                "description": wikiDetails['description'] if wikiDetails.get('description') and wikiDetails['description'] != "N/A" else "Manufacturer or Distributor of the linked foods and brands and more",
                "foods": [],
                "harmfulIngredients": set(),
                "aliases": set([canonical_name, raw]),
                "media": {"logoPhoto": wikiDetails.get('logoUrl'), "map": wikiDetails.get('website')},
                "website": wikiDetails.get('website'),
                "social_twitter": social.get('social_twitter'),
                "social_instagram": social.get('social_instagram'),
                "social_facebook": social.get('social_facebook'),
                "social_tiktok": social.get('social_tiktok'),
                "social_youtube": social.get('social_youtube')
            }
        else:
            canonical_brands[canonical_name]['aliases'].add(raw)

    print(f"Canonical brands (including stubs): {len(canonical_brands)}")

    # ---------- Pass 2: Link foods + ingredients using fuzzy lookups ----------
    print("\n--- Pass 2: Linking foods & ingredients (fuzzy matching + redirects) ---")
    normalized_keys = list(normalized_raw_index.keys())
    normalized_canonical_map = { normalize_name(k): k for k in canonical_brands.keys() }

    def fuzzy_lookup_canonical(raw_brand):
        if not raw_brand:
            return None
        # exact raw mapping
        if raw_brand in raw_name_to_canonical:
            return raw_name_to_canonical[raw_brand]
        # normalized exact mapping
        n = normalize_name(raw_brand)
        if n in normalized_raw_index:
            mapped_raw = normalized_raw_index[n]
            return raw_name_to_canonical.get(mapped_raw)
        # fuzzy match against normalized raw keys
        if normalized_keys:
            best, score = process.extractOne(n, normalized_keys, scorer=fuzz.token_sort_ratio)
            if score >= FUZZ_THRESHOLD:
                mapped_raw = normalized_raw_index.get(best)
                if mapped_raw:
                    return raw_name_to_canonical.get(mapped_raw)
        # fuzzy match against canonical names
        canonical_norm_keys = list(normalized_canonical_map.keys())
        if canonical_norm_keys:
            bestc, scorec = process.extractOne(n, canonical_norm_keys, scorer=fuzz.token_sort_ratio)
            if scorec >= FUZZ_THRESHOLD:
                return normalized_canonical_map.get(bestc)
        # Try a final redirect resolution (in case brand variant directly redirects)
        redirect_title = resolve_wikipedia_redirect(raw_brand)
        if redirect_title and redirect_title in canonical_brands:
            return redirect_title
        return None

    missing_stubs = 0
    for food in allFoods:
        raw_brand = food.get('brand_name')
        if not raw_brand or raw_brand == 'Unknown Brand':
            continue
        canonical = fuzzy_lookup_canonical(raw_brand)
        if canonical and canonical in canonical_brands:
            canonical_brands[canonical]['foods'].append(food.get('name'))
            canonical_brands[canonical]['aliases'].add(raw_brand)
        else:
            created = create_stub_brand(raw_brand)
            canonical_brands[created]['foods'].append(food.get('name'))
            print(f"  - No match for '{raw_brand}' -> created stub '{created}'")
            missing_stubs += 1

    print(f"Created {missing_stubs} stubs for unmatched raw brand names during linking.")

    # Link ingredients (harmfulIngredients)
    for ing in allIngredients:
        for brand_raw in ing.get('brands', []):
            if not brand_raw:
                continue
            canonical = fuzzy_lookup_canonical(brand_raw)
            if canonical and canonical in canonical_brands:
                canonical_brands[canonical]['harmfulIngredients'].add(ing.get('name'))
                canonical_brands[canonical]['aliases'].add(brand_raw)
            else:
                created = create_stub_brand(brand_raw)
                canonical_brands[created]['harmfulIngredients'].add(ing.get('name'))

    # ---------- Pass 3: Finalize output ----------
    print("\n--- Pass 3: Finalizing and saving brands.json ---")
    final_list = []
    for brand in canonical_brands.values():
        brand['harmfulIngredients'] = list(brand['harmfulIngredients'])
        brand['aliases'] = sorted(list(set(brand['aliases'])))
        # only save brands with foods attached
        if brand['foods']:
            final_list.append(brand)
        else:
            # skip brands with no food links (optional)
            print(f"  - Skipping '{brand['name']}' (no foods linked)")

    outPath = os.path.join(publicDir, BRANDS_FILE)
    with open(outPath, 'w', encoding='utf-8') as fw:
        json.dump(final_list, fw, indent=2, ensure_ascii=False)

    print(f"Saved {len(final_list)} brands to {outPath}")

if __name__ == "__main__":
    main()
