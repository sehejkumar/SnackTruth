import requests
from bs4 import BeautifulSoup
import json
import re
import time

#get all the urls needed to scrape
CSPI_API_URL = "https://www.cspi.org/api/tables/15"
CSPI_BASE_URL= "https://www.cspi.org"
WIKI_BASE_URL = "https://en.wikipedia.org/wiki/" 

#categories on the cspi website that categorize the ingredients
RATINGS = {"Avoid", "Caution", "Certain People Should Avoid", "Cut Back"}

#this function reads the cspi website and gets all the harmful ingredients
def getIngredientsFromAPI():
    try:
        response = requests.get(CSPI_API_URL, headers={"User-Agent" : "Mozilla/5.0"})
        response.raise_for_status()
        data = response.json()
        harmfulIngredients=[]
        for currRow in data.get("table_data",[]):
            currRating = currRow.get("cell_1")
            if currRating in RATINGS:
                nameHTML = currRow.get("cell_0_rich","")
                useCase = currRow.get("cell_2", "N/A").strip()
                whyHarmful = currRow.get("cell_3", "N/A").strip()
                #get URL and ingredient name from html
                match = re.search(r'href="([^"]+)".*?>(.*?)<', nameHTML)
                if match:
                    urlPath, ingName = match.groups()
                    #remove any parentheses and content inside to get the clean name
                    cleanName = re.sub(r"\s*\([^)]*\)", "", ingName).strip()
                    if urlPath.startswith("http"):
                        fullUrl = urlPath
                    else:
                        fullUrl = CSPI_BASE_URL + urlPath
                    harmfulIngredients.append({
                        "name": ingName.strip(),
                        "cleanName": cleanName,
                        "rating": currRating,
                        "url": fullUrl,
                        "whyHarmful": whyHarmful,
                        "useCase": useCase
                    })
        return harmfulIngredients
    except Exception as e:
        print("Error fetching from API:", e)
        return []
    
def getWikiDetails(ingredientName):
    #Get image and general info from its wiki page
    currIngredient = ingredientName.replace(" ", "_")
    wikiUrl = WIKI_BASE_URL + currIngredient

    try:
        response = requests.get(wikiUrl,headers={"User-Agent" : "Mozilla/5.0"})
        if response.status_code != 200:
            return {"image": None, "useCase": "N/A", "whereProduced": "Synthesized chemically in industrial facilities worldwide."}
        soup = BeautifulSoup(response.content, "html.parser")
        wikiBox = soup.find("table", class_="infobox")
        imageURL = None
        if wikiBox:
            image = wikiBox.find("img")
            if image and image.get("src"):
                imageURL = "https:" + image["src"]
        #default general info
        whereProduced =  "Synthesized chemically in industrial facilities worldwide."

        return {"image": imageURL, "whereProduced": whereProduced}
    except Exception as e:
        print(f"Error fetching Wiki for {ingredientName}:", e)
        return {"image": None, "whereProduced": "Synthesized chemically in industrial facilities worldwide."}
    
def main():
    #get the ingredients list from the CSPI website
    ingredientsList = getIngredientsFromAPI()

    print(f"Fetched {len(ingredientsList)} harmful ingredients from CSPI API")

    #null check
    if not ingredientsList:
        return
    finalIngredientsList = []
    #map that contained predefined alternatives for the different harmful ingredients
    alternativesMap ={
        "color": ["Annatto", "Beta-carotene", "Turmeric", "Beetroot Red"],
        "sweetener": ["Stevia", "Monk fruit extract", "Erythritol"],
        "preservative": ["Vitamin E (tocopherols)", "Rosemary extract", "Vinegar"],
        "emulsifier":["Lecithin", "Guar gum", "Xanthan gum"],
        "default": ["Natural alternatives", "Safer additives"]
    }

    for i, currIngredient in enumerate(ingredientsList, start=1):
        print(f"[{i}/{len(ingredientsList)}] Processing {currIngredient['name']} ...")
        #get details from wikipedia
        wikiDetails = getWikiDetails(currIngredient["cleanName"])
        #determine the alternative ingredients based on harmfulness
        useCase = currIngredient["useCase"].lower()
        if "color" in useCase or "dye" in useCase:
            alternatives = alternativesMap["color"]
        elif "sweetener" in useCase or "sugar" in useCase:
            alternatives = alternativesMap["sweetener"]
        elif "preservative" in useCase:
            alternatives = alternativesMap["preservative"]
        elif "emulsifier" in useCase or "thickener" in useCase:
            alternatives = alternativesMap["emulsifier"]
        else:
            alternatives = alternativesMap["default"]
        #construct the json
        ingredientsJson = {
            "id" : i,
            "name": currIngredient["name"],
            "cleanName": currIngredient["cleanName"],
            "alternatives": alternatives,
            "whyHarmful": currIngredient["whyHarmful"],
            "useCase": currIngredient["useCase"],
            "overconsumption": "Long-term overconsumption may lead to health issues. See 'Why It's Harmful' for specifics.",
            "whereProduced": wikiDetails["whereProduced"],
            "specificFoods": [], # Will be populated by getFoods.py
            "brands":[], # Will be populated by getFoods.py
            "media":{
                "map": None,
                "text": "Data attained from the Center for Science in the Public Interest and Wikipedia.",
                "image": wikiDetails["image"]
            }
        }

        finalIngredientsList.append(ingredientsJson)

        time.sleep(1.5)

    with open("harmfulIngredients.json","w", encoding="utf-8") as f:
        json.dump(finalIngredientsList,f,indent=2,ensure_ascii=False)
    
    print(f"\n✅ Success! Saved {len(finalIngredientsList)} ingredients to harmfulIngredients.json")

if __name__ == "__main__":
    main()