/*
This is the essential idea for the actual API that we will use
The api return will be some type of a JSON/CSV where we can easily extract data
based on the type of data liek brand, ingredients,  foods
*/

import Data from "../data/openfoodfacts.json";
//store data here after first fetch
let brandsCache = null;
let ingredientsCache = null;
let foodCache = null;

//Get the data based on the JSON file
export const api = {
  //Foods
  getFoods: async () =>{
    if(foodCache){
      return foodCache;
    }
    //use await and fetch to get foods from json
    const response = await fetch("/foods.json");
    foodCache = await response.json();
    return foodCache;
  },
  getFoodsByID: async (id) =>{
    if(!foodCache){
      await api.getFoods();
    }
    return foodCache.find((currFood)=> currFood.id == parseInt(id))
  },
  //brands
  getBrands: async () => {
    if (brandsCache) {
      return brandsCache;
    }
    // This line fetches the file from your 'public' folder
    const response = await fetch("/brands.json");
    brandsCache = await response.json();
    return brandsCache;
  },
  getBrandsByID: async (id) => {
    if (!brandsCache) {
      //populate the cache with the brand info
      await api.getBrands();
    }
    //get the brand based on its ID
    return brandsCache.find((brand) => brand.id === parseInt(id));
  },
  //harmful Ingredients
  //use fetch to get from webscaped json
  getIngredients: async () => {
    if (ingredientsCache) {
      return ingredientsCache;
    }
    //if not cached, call fetch
    const response = await fetch("/ingredients.json");
    ingredientsCache = await response.json();
    return ingredientsCache;
  },

  getIngredientsByID: async (id) => {
    //make sure the cache has values in it
    if (!ingredientsCache) {
      await api.getIngredients();
    }

    //find the item in cache based on id
    return ingredientsCache.find(
      (currIngredient) => currIngredient.id == parseInt(id)
    );
  },
};
