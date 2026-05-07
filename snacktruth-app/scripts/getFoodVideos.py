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
FOODS_FILE_PATH = os.path.join(PUBLIC_DIR, 'foods.json')
VIDEO_CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'food_video_cache.json')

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

def get_clean_food_category(category_str):
    """Cleans the raw category string from the food JSON."""
    if not category_str or not isinstance(category_str, str):
        return None
    
    clean_key = category_str.split(',')[0].strip().lower()
    
    if not clean_key or clean_key in ('undefined', 'unknown'):
        return None # Skip junk
        
    # Strip language codes
    if clean_key.startswith(('en:', 'es:', 'fr:')):
        clean_key = clean_key[3:]
        
    return clean_key

def main():
    print(f"\n--- Starting Curation for {FOODS_FILE_PATH} ---")
    
    try:
        with open(FOODS_FILE_PATH, 'r', encoding='utf-8') as f:
            data_list = json.load(f)
    except FileNotFoundError:
        print(f"FATAL: {FOODS_FILE_PATH} not found. Run food scraper first.")
        return
    except json.JSONDecodeError:
        print(f"FATAL: Could not decode {FOODS_FILE_PATH}.")
        return
        
    print(f"Loaded {len(data_list)} foods.")
    
    video_cache = load_video_cache(VIDEO_CACHE_FILE)

    # 1. Collect all unique, clean categories to search
    unique_search_keys = set()
    for item in data_list:
        clean_key = get_clean_food_category(item.get('category'))
        if clean_key:
            unique_search_keys.add(clean_key)
    
    categories_to_search = sorted(list(unique_search_keys - set(video_cache.keys())))
    
    print(f"Found {len(unique_search_keys)} unique categories. {len(categories_to_search)} are new.")

    # 2. Search for new categories and update cache
    if categories_to_search:
        print("Searching for new category videos...")
        try:
            for category in categories_to_search:
                search_query = f"what is {category}"
                print(f"Searching for: '{search_query}'...")
                video_id = search_youtube_video(category)
                video_cache[category] = video_id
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
        print("No new categories to search. Cache is up to date.")
            
    # 3. Assign video IDs to each food
    print("\nAssigning video IDs to all foods...")
    assigned_count = 0
    for item in data_list:
        clean_key = get_clean_food_category(item.get('category'))
        video_id = video_cache.get(clean_key) # Look up from cache
        if video_id:
            item['youtube_video_id'] = video_id
            assigned_count += 1

    print(f"Assigned a video ID to {assigned_count} foods.")

    # 4. Save the updated data file
    print(f"Saving updated list back to {FOODS_FILE_PATH}...")
    try:
        with open(FOODS_FILE_PATH, 'w', encoding='utf-8') as f:
            json.dump(data_list, f, indent=2, ensure_ascii=False)
        print(f"--- Curation for {FOODS_FILE_PATH} Complete! ---")
    except Exception as e:
        print(f"FATAL: Could not write to {FOODS_FILE_PATH}. Error: {e}")

if __name__ == "__main__":
    main()