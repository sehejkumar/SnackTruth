Based on my review of your codebase, here's a comprehensive technical report following the format and style of your Phase 1 and Phase 2 reports:

---

# SnackTruth Technical Report - Final Phase

## 1. Motivation / Purpose

SnackTruth aims to bring awareness to what's inside the popular foods that we eat, and the brands that produce them. We discuss the health and risk associated with these ingredients, and the potential effects of overconsumption.

### Project Goals

- Help consumers easily understand what's inside the foods they buy
- Visualize and expose relationships between brands, foods, and ingredients
- Identify and highlight harmful ingredients using external reference data
- Enable powerful search and filtering capabilities to find specific foods, brands, and ingredients
- Provide educational content through integrated YouTube videos

### Primary Public Surfaces

- **Backend API**: http://cs373-backend.snacktruth.me/api
- **API Documentation (Postman)**: SnackTruth API Collection
- **Frontend website**: https://snacktruth.me

## 2. High-level Architecture

### Layers & Components

#### Data Collection (Scrapers & Import Scripts)

- Python scripts aggregate data from public sources (Open Food Facts, FDC API, and Wikipedia)
- Data is normalized into a canonical JSON format and seeded into the PostgreSQL database
- The scrapers clean and unify naming inconsistencies across sources
- YouTube API integration for educational videos about foods and ingredients
- Image enrichment from Open Food Facts for consistent media presentation

#### Storage Layer (Database)

- PostgreSQL hosted on AWS RDS with full-text search capabilities
- Uses relational schema connecting brands, foods, ingredients, and harmful_ingredients
- Implements many-to-many relationships through junction tables
- PostgreSQL extensions enabled: `pg_trgm` (trigram similarity), `unaccent` (accent removal), and full-text search

#### API Layer (Backend)

- Flask REST API implemented in Python
- Endpoints serve model collections and instances in JSON format
- Hosted on AWS EC2
- Implements eager loading for efficient relational queries using SQLAlchemy's `selectinload`
- Advanced search with PostgreSQL full-text search, trigram similarity, and relevance ranking
- Dynamic highlighting of search terms in results
- Comprehensive filtering (harmful ingredients, brand associations, etc.)
- Multi-criteria sorting (name, relevance, harmful count, food count, etc.)

#### Frontend (Client)

- React single-page app with dynamic views for brands, foods, and ingredients
- Fetches data from the backend API under `/api/`
- Hosted via AWS S3 + CloudFront for scalability
- Tailwind CSS and shadcn/UI components for consistent, modern design
- Search interface with real-time highlighting of matched terms
- Filter and sort controls with dropdown menus
- Pagination for efficient data browsing
- YouTube video integration for educational content

#### CI/CD

- GitLab CI pipeline handles linting, tests, and deployment
- Dockerized backend and frontend for reproducible environments
- Automated testing with Postman collections and pytest

### Tools & Integrations

- Flask + SQLAlchemy (ORM)
- PostgreSQL (AWS RDS) with full-text search extensions
- YouTube Data API v3 for video content
- Open Food Facts API for product images
- FDC (FoodData Central) API for nutritional data
- Wikipedia API for brand information
- Postman (API documentation and tests)
- Docker + GitLab CI/CD
- AWS EC2, S3, and CloudFront for hosting
- React + Vite + Tailwind CSS + shadcn/UI

### Architecture Diagram

```
[External APIs] → [Scrapers/Ingestion]
                      ↓
            [PostgreSQL (AWS RDS)]
                      ↓
           [Flask Backend (EC2)] ← [Search & Filter Logic]
                      ↓
        [React Frontend (S3/CloudFront)]
                      ↓
                  [Users]
```

## 3. Models (Data Schema Overview)

### 3.1 Brand

- `id` - Unique identifier
- `name` - Brand name (indexed, unique)
- `founded` - Founding date
- `headquarters` - Headquarters location
- `parent_company` - Parent company name
- `description` - Brand description
- `products_sold` - JSON array of products
- `media` - JSON with logo and images
- `social_links` - JSON with social media URLs
- **Relationships**: Many-to-many with foods (via `food_brands`), many-to-many with ingredients (via `brand_ingredients`)

### 3.2 Food

- `id` - Unique identifier
- `name` - Food name (indexed)
- `brand_id` - Foreign key to primary brand
- `average_price` - Average retail price
- `characteristics` - JSON array of food characteristics
- `nutritional_value` - JSON with calories, fat, protein, carbs, etc.
- `ingredients_text` - Full ingredients list as text
- `harmful_ingredients` - JSON array of harmful ingredient names
- `media` - JSON with product images
- `upc` - Universal Product Code
- `category` - Food category
- `serving_size` - JSON with serving size information
- `food_attributes` - JSON with additional attributes
- `scores` - JSON with nutrition scores
- `youtube_video_id` - YouTube video ID for educational content
- **Relationships**: Many-to-many with brands (via `food_brands`), many-to-many with ingredients (via `food_ingredients`)

### 3.3 Ingredient

- `id` - Unique identifier
- `name` - Ingredient name (indexed, unique)
- `clean_name` - Normalized name for display
- `why_harmful` - Description of health risks
- `use_case` - Purpose in food products
- `overconsumption` - Effects of excessive consumption
- `where_produced` - Production locations
- `alternatives` - JSON array of alternative ingredients
- `media` - JSON with images
- `specific_foods` - JSON array of foods containing this ingredient
- `youtube_video_id` - YouTube video ID for educational content
- **Relationships**: Many-to-many with foods (via `food_ingredients`), many-to-many with brands (via `brand_ingredients`)

### 3.4 Harmful Ingredient

- `ingredient_id` - Primary key, foreign key to ingredients
- `category` - Category of harm (e.g., "Additive", "Preservative")
- `why_harmful` - Detailed explanation of health risks
- `use_case` - Purpose in food production
- `overconsumption` - Effects of excessive intake
- `where_produced` - Production information
- `alternatives` - JSON array of safer alternatives
- `media` - JSON with educational images
- `description` - General description
- `source_url` - Reference URL for information
- `specific_foods` - JSON array of foods containing this ingredient
- `brands` - JSON array of brands using this ingredient
- `youtube_video_id` - YouTube video ID
- **Relationships**: One-to-one with ingredient

## 4. Data Sources & Integration

### Primary Data Sources

- **Open Food Facts**: Product images, ingredients lists, and nutritional data
- **FDC (FoodData Central) API**: Nutritional information and food composition data
- **Wikipedia**: Brand information including founding dates, headquarters, parent companies, and descriptions
- **YouTube Data API v3**: Educational videos about foods, brands, and ingredients
- **Manual Curation**: Harmful ingredients data compiled from FDA and health research sources

### Integration Insight

Combining brand, food, and ingredient data with external harmful ingredient information created a unified dataset that supports cross-referencing between product composition and health impact. This integration revealed non-obvious links between brands and shared ingredients, enabling higher-level insights such as brand-level risk assessment and ingredient clustering.

The addition of YouTube videos provides educational context, helping users understand not just what ingredients are in their food, but why they matter. The many-to-many relationships allow us to show, for example, that Diet Coke connects to the Coca-Cola Company and contains Aspartame, while also showing all other Coca-Cola products and all other foods containing Aspartame.

## 5. Backend API — Endpoints & Documentation

**Base URL**: `/api/v1/` or `/api/`

### Brands

- `GET /brands` — Returns paginated list of brands
  - Query params: `q` (search), `has_harmful` (filter), `sort_by` (name, relevance), `sort_order` (asc, desc), `page`, `page_size`
  - Supports full-text search with relevance ranking
  - Returns highlights when `highlight=1` is passed
- `GET /brands/<id>` — Returns a single brand instance with related foods and ingredients
- `GET /brands/<name>` — Returns brand by name

### Foods

- `GET /foods` — Returns paginated list of foods
  - Query params: `q` (search), `brand_id` (filter), `ingredient` (filter), `has_harmful` (filter), `sort_by` (name, relevance, id), `sort_order`, `page`, `page_size`
  - Supports advanced search with highlighting
  - Includes harmful ingredients metadata
- `GET /foods/<id>` — Returns a single food with brand and ingredient details

### Ingredients

- `GET /ingredients` — Returns paginated list of ingredients
  - Query params: `q` (search), `used_in_foods` (filter), `sort_by` (name, relevance, food_count, brand_count, id), `sort_order`, `page`, `page_size`
  - Searches across ingredient name and harmful metadata
  - Returns highlights and harmful status
- `GET /ingredients/<id>` — Returns single ingredient instance with related foods and brands

### Utility Endpoints

- `GET /diag` — Diagnostic endpoint showing database connection and counts
- `POST /images/enrich` — Enriches database with images from Open Food Facts
- `POST /off/foods` — Ingests foods from Open Food Facts based on search query

## 6. Database Implementation

### Database Choice

PostgreSQL (AWS RDS) with the following extensions:
- `pg_trgm` for trigram similarity matching
- `unaccent` for accent-insensitive search
- Full-text search with `tsvector` and `tsquery`

### Schema

**Core Tables:**
- `brands(id, name, founded, headquarters, parent_company, description, media, social_links)`
- `foods(id, name, brand_id, average_price, characteristics, nutritional_value, ingredients_text, media, upc, category, serving_size, food_attributes, scores, harmful_ingredients, youtube_video_id)`
- `ingredients(id, name, clean_name, why_harmful, use_case, overconsumption, where_produced, alternatives, media, specific_foods, youtube_video_id)`
- `harmful_ingredients(ingredient_id, category, why_harmful, use_case, overconsumption, where_produced, alternatives, media, description, source_url, specific_foods, brands, youtube_video_id)`

**Junction Tables (Many-to-Many):**
- `brand_ingredients(brand_id, ingredient_id)` - Links brands to ingredients they use
- `food_ingredients(food_id, ingredient_id)` - Links foods to their ingredients
- `food_brands(food_id, brand_id)` - Links foods to brands that produce them

### Pagination

Implemented using SQLAlchemy's `paginate()` method with query parameters:
- `page` - Page number (default: 1)
- `page_size` or `per_page` - Items per page (default: 24)

Returns:
```json
{
  "items": [...],
  "page": 1,
  "page_count": 10,
  "page_size": 24,
  "count": 240
}
```

### Indexing Strategy

- Primary keys on all `id` columns
- Unique indexes on `brands.name` and `ingredients.name`
- Regular indexes on `foods.name` and foreign keys
- Composite indexes on junction tables for efficient joins

## 7. Frontend Implementation

### Framework

React 18 with Vite build system

### Structure

**Pages:**
- `/pages/Homepage.jsx` — Landing page with carousel and introduction
- `/pages/Models/BrandsPage.jsx` — Paginated brand listing with search/filter
- `/pages/Models/FoodsPage.jsx` — Food listing with search/filter/sort
- `/pages/Models/IngredientsPage.jsx` — Ingredient listing with search/filter/sort
- `/pages/Instances/BrandInstances.jsx` — Individual brand detail page
- `/pages/Instances/FoodInstances.jsx` — Individual food detail page
- `/pages/Instances/IngredientInstances.jsx` — Individual ingredient detail page
- `/pages/About.jsx` — Team information and project details
- `/pages/Search.jsx` — Unified search across all models

**Components:**
- `FilterAndSort.jsx` — Reusable search, filter, and sort controls
- `Pagination.jsx` — Pagination controls
- `HighlightedText.jsx` — Renders HTML with highlighted search terms
- `ModelPageLayout.jsx` — Layout wrapper for model listing pages
- `InstancePageLayout.jsx` — Layout wrapper for instance detail pages
- `RelatedLinks.jsx` — Shows related instances across models
- `navbar.jsx` — Navigation bar
- `footer.jsx` — Footer with team information

**Services:**
- `api.js` — Axios-based API client with base configuration
- `brand.jsx` — Brand-specific API calls
- `food.jsx` — Food-specific API calls
- `ingredient.jsx` — Ingredient-specific API calls
- `gitlab.jsx` — GitLab API integration for team stats

### Design

- Clean, minimal UX following modern design standards
- Consistent card-based layout with responsive grid system (3 columns on desktop, 1 on mobile)
- Uses Tailwind CSS for styling with custom color palette (green theme)
- shadcn/UI components for dropdowns, inputs, and buttons
- Fully responsive design with mobile-first approach
- Accessibility features including semantic HTML and ARIA labels

### Testing

**Frontend:**
- Unit tests with Jest and React Testing Library
- Tests for key pages: BrandsPage, FoodsPage, IngredientsPage, About, navbar
- Located in `/src/__tests__/`

**Backend:**
- pytest for Python backend tests
- Tests for all API endpoints
- Located in `/tests/`

## 8. Search & Filtering Implementation (Phase III)

### Search Features

#### Advanced PostgreSQL Full-Text Search

The backend implements a sophisticated multi-tier search ranking system:

1. **Phrase Match** (highest priority): Exact phrase matches using `phraseto_tsquery`
2. **All Terms Match**: All search terms present using `plainto_tsquery`
3. **Partial Match**: Some search terms present using `to_tsquery` with OR
4. **Fuzzy Match**: Trigram similarity for misspellings
5. **Substring Match**: Case-insensitive substring search
6. **Prefix Match**: Word-start and prefix matching

**Relevance Scoring:**
```python
score = (
    10.0 * phrase_rank +
     5.0 * all_terms_rank +
     2.0 * partial_rank +
     1.0 * phrase_similarity +
     0.9 * term_similarity +
     exact_phrase_bonus +
     prefix_bonus
)
```

#### Search Across Relationships

- **Foods**: Searches food name, category, ingredients text, brand name, and ingredient names
- **Brands**: Searches brand name, description, headquarters, and parent company
- **Ingredients**: Searches ingredient name and all harmful ingredient metadata (category, why harmful, use case, description, etc.)

#### Highlighting

When `highlight=1` is passed, the API returns HTML snippets with `<mark>` tags around matched terms:
- Extracts context windows (60 characters before/after match)
- Merges overlapping windows
- Returns up to 2 snippets per field
- All content is HTML-escaped for security
- Frontend renders using `dangerouslySetInnerHTML` with sanitization

Example response:
```json
{
  "name": "Diet Coke",
  "highlights": {
    "name": "Diet <mark>Coke</mark>",
    "ingredients_text": "...carbonated water, <mark>aspartame</mark>, caramel..."
  }
}
```

### Filtering Features

#### Brand Filters
- `has_harmful=true` — Show only brands with products containing harmful ingredients

#### Food Filters
- `brand_id=<id>` — Filter by specific brand
- `ingredient=<name>` — Filter by ingredient name
- `has_harmful=true` — Show only foods with harmful ingredients

#### Ingredient Filters
- `used_in_foods=true` — Show only ingredients actually used in foods

### Sorting Features

#### Foods
- Name (A-Z, Z-A)
- Relevance (when searching)
- Calories (Low to High, High to Low)
- Harmful Ingredients Count (Few to Many, Many to Few)
- ID (Ascending, Descending)

#### Brands
- Name (A-Z, Z-A)
- Relevance (when searching)
- Food Count (Low to High, High to Low)
- Harmful Count (Low to High, High to Low)
- Headquarters (A-Z, Z-A)
- ID (Ascending, Descending)

#### Ingredients
- Name (A-Z, Z-A)
- Relevance (when searching)
- Commonality (most to least common)
- Food Count (foods using this ingredient)
- Brand Count (brands using this ingredient)
- ID (Ascending, Descending)

### Frontend Search Component

The `FilterAndSort` component provides:
- Real-time search with 300ms debounce
- Dropdown for sort selection with visual feedback
- Checkboxes for filters
- Model-specific options (different sort/filter options for foods vs brands vs ingredients)
- Automatic highlight activation when searching

## 9. Challenges & Solutions

### Challenge 1: N+1 Query Problem

- **Problem**: Initial implementation caused hundreds of database queries per page load when loading relationships
- **Solution**: Implemented SQLAlchemy's `selectinload()` and `joinedload()` for eager loading. Changed relationship lazy loading strategy from `lazy="dynamic"` to `lazy="selectin"` for many-to-many relationships.

### Challenge 2: Search Performance

- **Problem**: Simple LIKE queries were slow and didn't handle fuzzy matching or relevance ranking
- **Solution**: Implemented PostgreSQL full-text search with `tsvector`, trigram similarity, and multi-tier relevance scoring. Added database indexes and enabled `pg_trgm` and `unaccent` extensions.

### Challenge 3: Complex Many-to-Many Relationships

- **Problem**: Foods could belong to multiple brands, and brands could have multiple shared ingredients across their products
- **Solution**: Implemented junction tables (`brand_ingredients`, `food_ingredients`, `food_brands`) to manage many-to-many relationships. Refined SQLAlchemy relationships to avoid circular dependencies and ensure proper cascade deletion.

### Challenge 4: Search Result Highlighting

- **Problem**: Users couldn't easily see why a result matched their search
- **Solution**: Implemented server-side highlighting with HTML `<mark>` tags. Created context windows around matches and merged overlapping regions. HTML-escaped all content for security.

### Challenge 5: Disparate Data Integration

- **Problem**: Scraping Wikipedia sometimes returned too much information or unrelated results
- **Solution**: Tightened search parameters, added name normalization, and implemented validation checks. Created manual override capability for edge cases.

### Challenge 6: Image Availability

- **Problem**: Not all foods/ingredients had images from APIs
- **Solution**: Created image enrichment service that fetches from Open Food Facts on-demand. Implemented fallback placeholder images and caching.

### Challenge 7: Frontend State Management

- **Problem**: Managing filter, sort, and pagination state across multiple pages was complex
- **Solution**: Lifted state to URL query parameters, allowing bookmarkable URLs and browser back/forward navigation. Used React hooks (`useState`, `useEffect`) with proper dependency management.

## 10. How to Onboard a New Developer

### Clone Repository

```bash
git clone https://gitlab.com/55085_10/cs373-fall-2025-55085_10.git
cd cs373-fall-2025-55085_10
```

### Backend Setup

```bash
cd snacktruth-backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables (create .env file)
DATABASE_URL=postgresql://user:pass@localhost/snacktruth
FLASK_APP=app
FLASK_ENV=development

# Initialize database
flask db upgrade

# Seed database
python seed.py

# Run development server
flask run
```

### Frontend Setup

```bash
cd snacktruth-app

# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build
```

### Running Tests

**Backend:**
```bash
cd snacktruth-backend
pytest
```

**Frontend:**
```bash
cd snacktruth-app
npm test
```

**API Tests:**
Import the Postman collection from `snacktruth-backend/postman/collection.json` and run the test suite.

### Database Access

The development database is PostgreSQL. To connect:
```bash
psql postgresql://user:pass@localhost/snacktruth
```

To run SQL queries programmatically:
```bash
cd snacktruth-backend
python run_sql.py
```

### Docker Setup (Alternative)

```bash
# Backend
cd snacktruth-backend
docker build -t snacktruth-backend .
docker run -p 5000:5000 snacktruth-backend

# Frontend
cd snacktruth-app
docker build -t snacktruth-frontend .
docker run -p 3000:3000 snacktruth-frontend
```

## 11. Testing

### Backend Tests

- **Framework**: pytest
- **Coverage**: All API endpoints, database models, search functionality
- **Location**: `/snacktruth-backend/tests/`
- **Run**: `pytest` or `pytest --cov=app` for coverage

Key test files:
- `test_backend.py` — API endpoint tests
- `test_schema_validation.py` — Data validation tests
- `conftest.py` — Test fixtures and configuration

### Frontend Tests

- **Framework**: Jest + React Testing Library
- **Coverage**: Pages and components
- **Location**: `/snacktruth-app/src/__tests__/`
- **Run**: `npm test`

Key test files:
- `about.test.jsx` — About page tests
- `BrandsPage.test.jsx` — Brands page tests
- `FoodsPage.test.jsx` — Foods page tests
- `IngredientsPage.test.jsx` — Ingredients page tests
- `navbar.test.jsx` — Navigation tests

### API Tests

- **Framework**: Postman/Newman
- **Location**: `/snacktruth-backend/postman/`
- **Run**: `newman run postman/collection.json -e postman/env.json`

Tests cover:
- All CRUD operations
- Search functionality
- Filtering and sorting
- Pagination
- Error handling

### Acceptance Tests

- **Framework**: Selenium (Python)
- **Location**: `/snacktruth-app/tests/test_acceptance.py`
- **Run**: `python test_acceptance.py`

Tests user workflows:
- Navigation between pages
- Search and filter interactions
- Pagination controls
- Link navigation between related instances

## 12. Hosting & Deployment

### Production URLs

- **Frontend**: https://snacktruth.me (AWS S3 + CloudFront)
- **Backend API**: http://cs373-backend.snacktruth.me (AWS EC2)
- **Database**: AWS RDS PostgreSQL

### Infrastructure

- **Frontend**: Static files hosted on AWS S3 with CloudFront CDN
- **Backend**: Flask application on AWS EC2 with Gunicorn/Nginx
- **Database**: PostgreSQL on AWS RDS (Multi-AZ for redundancy)
- **Domain**: Route 53 for DNS management

### CI/CD Pipeline

GitLab CI automatically:
1. Runs linters (ESLint, Pylint)
2. Runs unit tests (Jest, pytest)
3. Runs API tests (Newman/Postman)
4. Builds Docker images
5. Deploys to AWS (on main branch)

Pipeline configuration: `.gitlab-ci.yml`

## 13. Future Work

### Planned Enhancements

1. **Advanced Search**
   - Cross-model search (search all models simultaneously)
   - Search history and saved searches
   - Smart suggestions and autocomplete

2. **User Features**
   - User accounts and authentication
   - Favorite foods/brands/ingredients
   - Personalized dietary restriction filters
   - Shopping lists and meal planning

3. **Data Enhancements**
   - Pricing data and store availability
   - User reviews and ratings
   - Allergen tracking beyond harmful ingredients
   - Nutrition score visualization (e.g., Nutri-Score)

4. **Performance**
   - Redis caching layer
   - GraphQL API for flexible queries
   - Optimistic loading and prefetching
   - Service worker for offline support

5. **Analytics**
   - Dashboard showing ingredient trends
   - Brand comparison tools
   - Health impact visualization
   - Geographic availability maps

6. **Accessibility**
   - Screen reader optimization
   - Keyboard navigation improvements
   - High contrast mode
   - Multi-language support
