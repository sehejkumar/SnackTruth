import pytest

def test_ping(client):
    """Test health check endpoint"""
    resp = client.get("/api/ping")
    assert resp.status_code == 200
    assert resp.get_json() == {"ok": True} 

def test_list_brands(client):
    """Test brands listing endpoint"""
    resp = client.get("/api/brands")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    assert len(data["items"]) >= 1
    assert data["items"][0]["name"] == "TestBrand"

def test_list_foods(client):
    """Test foods listing endpoint"""
    resp = client.get("/api/foods")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    assert len(data["items"]) >= 1
    assert data["items"][0]["name"] == "TestFood"

def test_get_food_by_id(client):
    """Test getting specific food by ID"""
    # First get the ID
    list_resp = client.get("/api/foods?q=TestFood")
    assert list_resp.status_code == 200
    items = list_resp.get_json()["items"]
    assert len(items) > 0
    food_id = items[0]["id"]
    
    resp = client.get(f"/api/foods/{food_id}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["name"] == "TestFood"


def test_get_brand_by_id(client):
    """Test getting specific brand by ID or Name (Brands support name lookup)"""
    resp = client.get("/api/brands/TestBrand")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["name"] == "TestBrand"

def test_list_ingredients(client):
    """Test ingredients listing endpoint"""
    resp = client.get("/api/ingredients")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    assert isinstance(data["items"], list)

def test_get_ingredient_by_id(client):
    """Test getting specific ingredient by ID"""
    ingredients_resp = client.get("/api/ingredients")
    ingredients_data = ingredients_resp.get_json()
    if ingredients_data["items"]:
        ingredient_id = ingredients_data["items"][0]["id"]
        ingredient_name = ingredients_data["items"][0]["name"]
        resp = client.get(f"/api/ingredients/{ingredient_id}")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["name"] == ingredient_name