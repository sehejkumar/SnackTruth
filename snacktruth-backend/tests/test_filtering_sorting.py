import pytest

def test_filter_foods_by_brand(client):
    """Test filtering foods by brand"""
    # Get brand ID first
    brand_resp = client.get("/api/brands/TestBrand")
    assert brand_resp.status_code == 200
    brand_id = brand_resp.get_json()["id"]

    resp = client.get(f"/api/foods?brand_id={brand_id}")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    # All returned foods should belong to TestBrand
    for food in data["items"]:
        # Use the actual field name from your response
        assert food.get("brand_name") == "TestBrand" or food.get("brandName") == "TestBrand"

def test_filter_foods_by_ingredient(client):
    """Test filtering foods by ingredient"""
    resp = client.get("/api/foods?ingredient=sugar")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    # Should return foods that contain 'sugar' in ingredients

def test_sort_foods_by_name(client):
    """Test sorting foods by name"""
    resp = client.get("/api/foods?sort=name")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    
    # Check if items are sorted alphabetically by name
    if len(data["items"]) > 1:
        names = [food["name"] for food in data["items"]]
        assert names == sorted(names)

def test_sort_foods_by_name_desc(client):
    """Test sorting foods by name descending"""
    resp = client.get("/api/foods?sort=name&sort_order=desc")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    
    # Check if items are sorted reverse alphabetically
    if len(data["items"]) > 1:
        names = [food["name"] for food in data["items"]]
        assert names == sorted(names, reverse=True)

def test_filter_and_sort_combined(client):
    """Test combining filter and sort"""
    # Get brand ID first
    brand_resp = client.get("/api/brands/TestBrand")
    assert brand_resp.status_code == 200
    brand_id = brand_resp.get_json()["id"]

    resp = client.get(f"/api/foods?brand_id={brand_id}&sort=name")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    
    # All foods should be from TestBrand and sorted by name
    for food in data["items"]:
        # Use the actual field name from your response
        assert food.get("brand_name") == "TestBrand" or food.get("brandName") == "TestBrand"
    
    if len(data["items"]) > 1:
        names = [food["name"] for food in data["items"]]
        assert names == sorted(names)

def test_pagination_with_filters(client):
    """Test that pagination works with filters"""
    # Get brand ID first
    brand_resp = client.get("/api/brands/TestBrand")
    assert brand_resp.status_code == 200
    brand_id = brand_resp.get_json()["id"]

    resp = client.get(f"/api/foods?brand_id={brand_id}&page=1&page_size=2")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    # Use the actual pagination field names from your response
    assert "page_count" in data or "total_pages" in data or "page" in data
    assert len(data["items"]) <= 2

def test_empty_filter_results(client):
    """Test filtering for non-existent brand returns empty results"""
    resp = client.get("/api/foods?brand_id=999999")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "items" in data
    # Should return empty list, not error
    assert isinstance(data["items"], list)
    assert len(data["items"]) == 0

def test_invalid_sort_parameter(client):
    """Test that invalid sort parameter doesn't break the API"""
    resp = client.get("/api/foods?sort=invalid_field")
    assert resp.status_code == 200  # Should still return 200, might use default sort
    data = resp.get_json()
    assert "items" in data