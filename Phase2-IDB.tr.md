# SnackTruth Technical Documentation

## 1. Motivation / Purpose

SnackTruth aims to bring awareness to what's inside the popular foods that we eat, and the brands that produce them. We discuss the health and risk associatied with these ingredients, and th potential effects of overconsumptions. 

### Project Goals

- Help consumers easily understand what's inside the foods they buy
- Visualize and expose relationships between brands, foods, and ingredients
- Identify and highlight harmful ingredients using external reference data

### Primary Public Surfaces

- **Backend API**: http://cs373-backend.snacktruth.me/api
- **API Documentation (Postman)**: SnackTruth API Collection
- **Frontend website**: https://snacktruth.me

## 2. High-level Architecture

### Layers & Components

#### Data Collection (Scrapers & Import Scripts)

- Python scripts aggregate photo and brand data from public sources (Open Food Facts and Wikipedia)
- Data is normalized into a canonical JSON format and seeded into the PostgreSQL database
- The scrapers clean and unify naming inconsistencies across sources

#### Storage Layer (Database)

- PostgreSQL hosted on AWS RDS
- Uses relational schema connecting brands, foods, ingredients, and harmful_ingredients

#### API Layer (Backend)

- Flask REST API implemented in Python
- Endpoints serve model collections and instances in JSON format
- Hosted on AWS EC2
- Implements eager loadings for efficient relational queries

#### Frontend (Client)

- React single-page app with dynamic views for brands, foods, and ingredients
- Fetches data from the backend API under `/api/`
- Hosted via AWS S3 + CloudFront for scalability

#### CI/CD

- GitLab CI pipeline handles linting, tests, and deployment
- Dockerized backend and frontend for reproducible environments

### Tools & Integrations

- Flask + SQLAlchemy (ORM)
- PostgreSQL (AWS RDS)
- Postman (API documentation and tests)
- Docker + GitLab CI/CD
- AWS EC2, S3, and CloudFront for hosting

### Architecture Diagram
```
[Scrapers] → [PostgreSQL (AWS RDS)] → [Flask Backend (EC2)] → [React Frontend (S3/CloudFront)]
```

## 3. Models (Data Schema Overview)

### 3.1 Brand

- `id`
- `name`
 - `founded`
 - `headquarters`
 - `parentCompany`
 - `description`
 - `media`
- **Relationships**: foods, ingredients

### 3.2 Food

- `id`
- `name`
- `brand` (FK → Brand)
- `ingredients`
- `nutritionalValue`
- `harmfulIngredients`
- `media`
- **Relationships**: brand, ingredients

### 3.3 Ingredient

- `id`
- `name`
- `whyHarmful`
- `useCase`
- `overConsumption`
- `alternatives`
- `media`
- **Relationships**: brands, foods


## 4. Data Sources & Integration

### Primary Data Sources

- Brand and food datasets collected manually and via APIs (FDC Food Collection API)
- Images from Open Food Facts
- Harmful Ingredients from FDC API 
- Brand information scraped from individual wikipedia pages

### Integration Insight

Combining brand, food, and ingredient data with external harmful ingredient information created a unified dataset that supports cross-referencing between product composition and health impact. This integration revealed non-obvious links between brands and shared ingredients, enabling higher-level insights such as brand-level risk assessment and ingredient clustering. It's amazing how we can connect all three models. For example, we can connect Diet Coke to the Coca Cola Company and contains Aspartame.


## 5. Backend API — Endpoints & Documentation

**Base URL**: `/api/v1/`

### Brands

- `GET /brands` — Returns paginated list of brands
- `GET /brands/<id>` — Returns a single brand instance (optionally includes foods and ingredients)

### Foods

- `GET /foods` — Returns paginated list of foods
- `GET /foods/<id>` — Returns a single food with brand and ingredient details

### Ingredients

- `GET /ingredients` — Returns paginated list of ingredients
- `GET /ingredients/<id>` — Returns single ingredient instance

### Harmful Ingredients

- `GET /harmful-ingredients` — Returns list of harmful ingredients with category and description
- `GET /harmful-ingredients/<id>` — Returns one harmful ingredient entry

## 6. Database Implementation

### Database Choice

PostgreSQL (AWS RDS)

### Schema

- `brands(id, name)`
- `foods(id, name, brand_id)`
- `ingredients(id, name)`
- `harmful_ingredients(id, name, category, description, source_url)`

**Junction tables**:
- `brand_ingredients(brand_id, ingredient_id)`
- `food_ingredients(food_id, ingredient_id)`

### Pagination

Implemented using query parameters (`size`, `start`) in all list endpoints.

## 7. Frontend Implementation

### Framework

React (Vite setup)

### Structure

- `/pages/Brands.jsx` — Displays paginated brand list
- `/pages/Foods.jsx` — Displays food list with ingredients and brand info
- `/pages/Ingredients.jsx` — Displays all ingredients and their relationships
- `/pages/HarmfulIngredients.jsx` — Dedicated page showing harmful ingredient data

### Design

- Minimal, clean UX following modern design standards
- Consistent card-based layout with responsive grid system
- Uses Tailwind for styling and shadcn/UI components

### Testing

- Unit tests with Jest
- API integration tests with Postman

## 8. Challenges & Solutions

### Disparate Data Integration

- **Problem**: Scraping Wikipedia presented "too much" information somtimes, returning an abundance of unrelated results.
- **Solution**: Tightened up search parameters, refined until we redceived desired results.

### Complex Relationships

- **Problem**: Foods could belong to brands and share ingredients with others
- **Solution**: Implemented association tables (`brand_ingredients`, `food_ingredients`) to manage many-to-many relationships

### Efficient API Queries

- **Problem**: N+1 query issues with SQLAlchemy
- **Solution**: Used `lazy="selectin"` and joined relationships for efficient eager loading

## 9. How to Onboard a New Developer

### Clone Repositories
```bash

git clone https://gitlab.com/55085_10/cs373-fall-2025-55085_10.git

```

### Set Up Environment
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Initialize Database
```bash
flask db upgrade
flask seed-db
```

### Run Locally
```bash
flask run
npm run dev
```

### Test API

Run Postman collection to verify endpoints.

## 10. Future Work

- Improve search and filtering
- Add pricing and where to buy links for foods
- Improve CI/CD deployment automation