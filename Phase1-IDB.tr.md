# SnackTruth Technical Report

## Motivation

To bring awareness to the unhealthy ingredients in popular food items and the brands that continue to use them. We will also discuss the health risks associated with these ingredients and the potential effects of overconsumption. In addition to toxic ingredients, we will include common allergens that put certain people at risk.

The primary motivation is to raise awareness among the general public about the ingredients they put into their bodies and draw attention to corporations that prioritize profits through the use of GMOs and processed ingredients over their clients' health. We aim to support people who do not have the resources to research harmful ingredients and are most likely exposed to processed foods.

---

## User Stories

**Estimated time:** 3 hours  
**Actual time:** 5 hours

### Story 1: Page Descriptions
> "As a first time user I would like each main page to have a descriptive title/introductory sentence so that I can immediately understand the purpose of the page or what I can look for in it."

**Implementation:** We added a sentence describing the page below the type, displayed in red.

### Story 2: Healthy Alternatives
> "As a user I would like to find healthy alternatives to snacks that I currently eat. I noticed you have a search bar but maybe including a list of popular snacks and their alternatives would be useful or creating a search feature that is just for that?"

**Implementation:** This will be implemented in future phases. Currently, we already have alternatives for unhealthy ingredients.

### Story 3: Clickable Links
> "As a user, on the 'Foods' page I would like to have the brand and ingredient names listed on each food card (like the 'Danone,' 'BHA') to be clickable links, so I can easily navigate to their respective detail pages and learn more about them."

**Implementation:** This feature has been implemented. Links now take you to their respective pages.

### Story 4: Dietary Restriction Icons
> "Some users may have dietary restrictions (such as being vegan/gluten free). I think it would be useful to include simple icons on the 'Foods' page so that those users can identify what snacks are safe for them to eat. Think of the icons at a store like HEB where they have specific gluten free/kosher icons."

**Implementation:** The icons are now there, such as contains dairy allergens, gluten-free, and not vegan. 

### Story 5: Ingredient Purpose Information
> "As someone who is not familiar with chemistry, I am not sure what the purpose of ingredients like BHA, Acrylamide, etc., are. This is so I can know why they put that into my food and so I can make an informed decision on what I decide to consume."

**Status:**  This is now listed as why it's used. For example, for acrylamide it says it is used as a thickening agent. 

---

## RESTful API

**Status:** Non-functional until Phase 2

**Documentation:** [Postman API Documentation](https://documenter.getpostman.com/view/48861002/2sB3QGsAZH)

**Base URL:** `snacktruth.me`

**Design:** One API, three models: `/brands`, `/ingredients`, `/foods`

### Data Models

#### Brands
- `id` - Unique identifier
- `name` - Brand name
- `stores` - List of stores where sold
- `suppliers` - List of suppliers
- `average_revenue` - Average revenue (integer)
- `products_sold` - List of products
- `producers` - List of producers
- `foods` - List of associated foods
- `harmful_ingredients` - List of harmful ingredients
- `media` - Logo photo

#### Foods
- `id` - Unique identifier
- `name` - Food name
- `average_price` - Average price
- `characteristics` - List of characteristics
- `nutritional_value` - Calories, fat, carbohydrates, proteins
- `ingredients` - List of ingredients
- `brands` - List of associated brands
- `harmful_ingredients` - List of harmful ingredients
- `media` - Photo of food

#### Harmful Ingredients
- `id` - Unique identifier
- `name` - Ingredient name
- `alternatives` - List of alternative ingredients
- `why_harmful` - Description of health risks
- `use_case` - Purpose in food products
- `effects` - Effects of overconsumption
- `where_produced` - Production locations
- `specific_foods` - List of foods containing this ingredient
- `brands` - List of brands using this ingredient
- `media` - Image of ingredient

### API Endpoints

#### Brands
- `GET /brands` - Returns all brands listed
- `GET /brands/:name` - Returns information for a specific brand

**Goals:** List all available brands or retrieve detailed information about a specific brand.

#### Foods
- `GET /foods` - Returns all food items available
- `GET /food/:name` - Returns details for a specific food item

**Examples:**
- `GET /food/yogurt`
- `GET /food/potato-chips`

**Goals:** List all available foods or retrieve information about a specific food. Could also filter by ingredient to show all foods containing a certain item.

#### Ingredients
- `GET /ingredients` - Returns all harmful ingredients available
- `GET /ingredients/:name` - Returns information for a specific harmful ingredient

**Goals:** List all available ingredients or retrieve detailed information about a specific ingredient.

### Error Codes
- `404` - Not Found
- `400` - Bad Request

---

## Tools & Technologies

- **React** - Used for building the static website
- **GitLab** - Version control system for tracking changes (push, commit, pull) and issue management
- **AWS** - Used to create and host a static website with at least 14 pages
- **Postman** - Used to design the RESTful API

---

## Hosting

**URL:** [https://snacktruth.me/](https://snacktruth.me/)

This is a mock site served via AWS CloudFront + S3 + Route 53.

**Target Audience:** Software developers (as opposed to end users)

---

## Challenges

- **Postman Learning Curve:** It was initially difficult to understand Postman and how to use it effectively. Once we learned how to publish documentation, the process became more manageable.

- **AWS Configuration:** Setting up AWS presented some challenges, particularly with CloudFront and S3 integration, but we successfully resolved these issues.