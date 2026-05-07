import json
import os
import time
import re
from dotenv import load_dotenv
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# --- Load Environment Variables ---
load_dotenv()
YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY') 
if not YOUTUBE_API_KEY:
    print("FATAL: YOUTUBE_API_KEY not found in .env file.")
    exit(1)

# --- Configuration ---
PUBLIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public')
INGREDIENTS_FILE_PATH = os.path.join(PUBLIC_DIR, 'ingredients.json')
VIDEO_CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ingredient_video_cache.json')

def load_video_cache(cache_file_path):
    """Loads the video cache file if it exists."""
    if os.path.exists(cache_file_path):
        print(f"Loading existing video cache from {cache_file_path}")
        try:
            with open(cache_file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError:
            print("Warning: cache file is corrupt. Starting with a new cache.")
            return {}
    return {}

def save_video_cache(cache_data, cache_file_path):
    """Saves the video cache to a file."""
    try:
        with open(cache_file_path, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, indent=2, ensure_ascii=False)
        print(f"\nSuccessfully saved video cache to {cache_file_path}")
    except Exception as e:
        print(f"\nError saving video cache: {e}")

def search_youtube_video(query):
    """Searches YouTube for the top video and returns its video ID."""
    try:
        youtube = build('youtube', 'v3', developerKey=YOUTUBE_API_KEY)
        search_response = youtube.search().list(
            q=query,
            part='snippet',
            maxResults=1,
            type='video',
            safeSearch='strict',
            relevanceLanguage='en',
            videoDuration='medium',
            videoDefinition='high'
        ).execute()
        
        results = search_response.get('items', [])
        if results:
            video_id = results[0].get('id', {}).get('videoId')
            video_title = results[0].get('snippet', {}).get('title', 'Unknown Title')
            print(f"  -> Found: '{video_title}' (ID: {video_id})")
            return video_id
        else:
            print(f"  -> No video found.")
            return None
    except HttpError as e:
        raise e # Re-raise to be caught by the main loop
    except Exception as e:
        print(f"  -> An unexpected error occurred: {e}")
        return None

def main():
    print(f"\n--- Starting Curation for {INGREDIENTS_FILE_PATH} ---")
    
    try:
        with open(INGREDIENTS_FILE_PATH, 'r', encoding='utf-8') as f:
            data_list = json.load(f)
    except FileNotFoundError:
        print(f"FATAL: {INGREDIENTS_FILE_PATH} not found. Run ingredient scraper first.")
        return
    except json.JSONDecodeError:
        print(f"FATAL: Could not decode {INGREDIENTS_FILE_PATH}.")
        return
        
    print(f"Loaded {len(data_list)} ingredients.")
    
    video_cache = load_video_cache(VIDEO_CACHE_FILE)

    # 1. Collect all unique ingredient names to search
    unique_search_keys = set()
    for item in data_list:
        search_key = item.get('name')
        if search_key and isinstance(search_key, str) and search_key.lower() not in ('undefined', 'unknown'):
            unique_search_keys.add(search_key)
    
    ingredients_to_search = sorted(list(unique_search_keys - set(video_cache.keys())))
    
    print(f"Found {len(unique_search_keys)} unique ingredients. {len(ingredients_to_search)} are new.")

    # 2. Search for new ingredients and update cache
    if ingredients_to_search:
        print("Searching for new ingredient videos...")
        try:
            for name in ingredients_to_search:
                search_query = f"what is {name}"
                print(f"Searching for: '{search_query}'...")
                video_id = search_youtube_video(search_query) # Use the full name
                video_cache[name] = video_id
                time.sleep(0.5)
        except HttpError as e:
            if 'quotaExceeded' in str(e):
                print("\n--- QUOTA EXCEEDED ---")
            else:
                print(f"\n--- API ERROR: {e} ---")
        finally:
            print("Stopping search. Saving progress to cache...")
            save_video_cache(video_cache, VIDEO_CACHE_FILE)
    else:
        print("No new ingredients to search. Cache is up to date.")
            
    # 3. Assign video IDs to each ingredient
    print("\nAssigning video IDs to all ingredients...")
    assigned_count = 0
    for item in data_list:
        search_key = item.get('name')
        video_id = video_cache.get(search_key) # Look up from cache
        if video_id:
            item['youtube_video_id'] = video_id
            assigned_count += 1

    print(f"Assigned a video ID to {assigned_count} ingredients.")

    # 4. Save the updated data file
    print(f"Saving updated list back to {INGREDIENTS_FILE_PATH}...")
    try:
        with open(INGREDIENTS_FILE_PATH, 'w', encoding='utf-8') as f:
            json.dump(data_list, f, indent=2, ensure_ascii=False)
        print(f"--- Curation for {INGREDIENTS_FILE_PATH} Complete! ---")
    except Exception as e:
        print(f"FATAL: Could not write to {INGREDIENTS_FILE_PATH}. Error: {e}")

if __name__ == "__main__":
    main()