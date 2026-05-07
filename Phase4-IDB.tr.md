
# SnackTruth Technical Report - Phase 4 (Final)

## 1. Motivation / Purpose

SnackTruth aims to bring awareness to what's inside the popular foods that we eat, and the brands that produce them. We discuss the health and risk associated with these ingredients, and the potential effects of overconsumption. In this final phase, we have expanded the platform to include data visualizations that provide high-level insights into our data and integrated external data from GreenSight to explore environmental impacts.

### Project Goals

- Help consumers easily understand what's inside the foods they buy
- Visualize and expose relationships between brands, foods, and ingredients
- Provide interactive data visualizations to uncover trends in harmful ingredients and brand practices
- Correlate food production data with environmental insights from external providers
- Identify and highlight harmful ingredients using external reference data
- Enable powerful search and filtering capabilities

### Primary Public Surfaces

- **Backend API**: http://cs373-backend.snacktruth.me/api
- **Frontend website**: https://snacktruth.me
- **Provider Visualizations**: https://snacktruth.me/provider-visualizations

## 2. High-level Architecture

### Layers & Components

#### Data Collection & Integration
- **Internal Scrapers**: Python scripts aggregate data from Open Food Facts, FDC API, and Wikipedia.
- **External Integration**: Consumption of the GreenSight API for provider visualizations (Pollutants, Communities, Monitoring Stations).

#### Storage Layer (Database)
- **PostgreSQL (AWS RDS)**: Relational database with `pg_trgm` and full-text search extensions.
- **Static Data Store**: JSON files serve as a high-performance read layer for complex aggregation visualizations.

#### API Layer (Backend)
- **Flask REST API**: Serves model data and new visualization endpoints.
- **Visualization Blueprints**: Dedicated endpoints (`/api/ingredient_counts`, etc.) that aggregate data for frontend charts.
- **Advanced Search**: Multi-tier relevance scoring system using PostgreSQL full-text search.

#### Frontend (Client)
- **React 18 + Vite**: Single-page application.
- **D3.js**: Implements custom, interactive data visualizations (Bar, Donut, Bubble, and Map charts).
- **Tailwind CSS**: Maintained consistent styling across new visualization pages.

### Architecture Diagram

```
[External APIs]      [GreenSight API]
      ↓                     ↓
[Scrapers/Ingestion] [React Frontend (Visualizations)]
      ↓                     ↑
[PostgreSQL/JSON] → [Flask Backend]
```

## 3. Models (Data Schema Overview)

The core data models remain consistent with Phase 3, focusing on the relationships between:

- **Brand**: Companies producing foods (fields: `products_sold`, `social_links`, etc.)
- **Food**: Individual food items (fields: `nutritional_value`, `ingredients_text`, `scores`)
- **Ingredient**: Components of foods (fields: `why_harmful`, `overconsumption`)
- **Harmful Ingredient**: Specialized metadata for risky ingredients.

## 4. Visualizations (Phase 4 Features)

We implemented six interactive visualizations to provide deeper insights: 3 analyzing our own data ("Self") and 3 analyzing our Provider's data ("GreenSight").

### 4.1 Self Visualizations (SnackTruth Data)
*Implemented using D3.js and React*

1.  **Top 15 Harmful Ingredients by Food Count** (Bar Chart)
    -   **Goal**: Identify which harmful ingredients are most pervasive in our database.
    -   **Insight**: Shows that ingredients like "Dextrose" and "Corn Syrup" appear in hundreds of products.
    -   **API**: `/api/ingredient_counts`

2.  **Top 10 Brands by Harmful Ingredient Variety** (Donut Chart)
    -   **Goal**: Highlight brands that use the widest variety of harmful additives.
    -   **Insight**: Visualizes the proportion of "risky" diversity among top brands, grouping smaller contributors into "All Other Brands".
    -   **API**: `/api/brand_ingredient_counts`

3.  **Food Macros: Fat vs. Sugar vs. Sodium** (Bubble Chart)
    -   **Goal**: Correlate macronutrients to see if "low fat" implies "high sugar".
    -   **Data**: X-axis (Sugar), Y-axis (Fat), Bubble Size (Sodium).
    -   **API**: `/api/food_macros`

### 4.2 Provider Visualizations (GreenSight Data)
*Data sourced from GreenSight API (Environmental Monitoring)*

1.  **Top 15 Most Prevalent Pollutants** (Bar Chart)
    -   **Goal**: Compare pollutant levels across monitoring stations.
    -   **Implementation**: Fetches `/pollutant` sorted by mean measurement.

2.  **Community Pollution vs. Median Income** (Bubble Chart)
    -   **Goal**: Explore environmental justice questions (e.g., are lower-income areas more polluted?).
    -   **Data**: X-axis (Median Income), Y-axis (Pollution Score), Size (Population).

3.  **Geographic Distribution** (Map Chart)
    -   **Goal**: Map communities and monitoring stations.
    -   **Implementation**: Uses D3 geo-projections to render lat/long coordinates of GreenSight stations.

## 5. Backend API — New Endpoints

In addition to the CRUD and Search endpoints detailed in Phase 3, we added:

-   `GET /api/ingredient_counts`: Returns aggregated counts of foods per harmful ingredient.
-   `GET /api/brand_ingredient_counts`: Returns brands ranked by count of unique harmful ingredients.
-   `GET /api/food_macros`: Returns nutritional vectors (fat, sugar, sodium) for bubble chart rendering.

## 6. Search & Filtering (Refined)

The advanced search system remains a core feature, utilizing:
-   **Weighted Ranking**: Phrases (10.0) > All Terms (5.0) > Partial (2.0) > Fuzzy (1.0).
-   **Highlighting**: Server-side generation of HTML snippets with `<mark>` tags.
-   **Cross-Referencing**: Searching "Coca-Cola" finds the brand, the soda (Food), and ingredients produced by them.

## 7. Challenges & Solutions (Phase 4)

### Challenge 1: D3.js Integration with React
-   **Problem**: D3 manipulates the DOM directly, which conflicts with React's virtual DOM.
-   **Solution**: Used `useRef` hooks to give D3 a specific entry point (SVG element) and `useEffect` to run D3 logic only when data changes, ensuring smooth updates without rendering conflicts.

### Challenge 2: Provider Data Pagination
-   **Problem**: The GreenSight API paginates results (50 per page), but our visualizations needed the full dataset to be accurate (e.g., finding the *global* max/min for scales).
-   **Solution**: Implemented a recursive fetching utility `fetchAllPages` in `ProviderVisualizations.jsx` that loops through all pages until `page > totalPages` before rendering the charts.

### Challenge 3: Aggregation Performance
-   **Problem**: Calculating "count of harmful ingredients per brand" involves joining four tables (`brands` -> `brand_ingredients` -> `ingredients` -> `harmful_ingredients`), which was slow on the fly.
-   **Solution**: utilized a hybrid approach where complex aggregations are pre-computed or loaded from optimized JSON dumps (`load_data` utility), ensuring the visualization dashboard loads instantly.

## 8. How to Onboard a New Developer

### Setup

```bash
# Frontend
cd snacktruth-app
npm install  # Installs d3 and other new deps
npm run dev
```

### Running Visualization Tests
We added specific checks for visualization data structures:
```bash
# Backend
pytest tests/test_visualizations.py
```

## 9. Future Work

1.  **Interactive Filtering on Charts**: Clicking a bar in the "Harmful Ingredients" chart could filter the main Food list to show those products.
2.  **Real-time Data Updates**: Replace static JSON loading for visualizations with cached Redis queries to reflect real-time database edits.
3.  **User Personalization**: Allow users to save specific visualizations or comparisons to a dashboard.

