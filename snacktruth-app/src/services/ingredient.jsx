import axios from "axios"

const BASE = import.meta.env.VITE_BACKEND_BASE ?? ""

export async function getIngredients({
  q = "",
  page = 1,
  pageSize = 24,
  usedInFoods = false,
  sortBy = "name",
  sortOrder = "asc",
} = {}) {
  try {
    const params = {
      page,
      page_size: pageSize,
      sort_by: sortBy || "name",
      sort_order: sortOrder,
    }

    const qTrim = (q || "").trim()
    if (qTrim) {
      params.q = qTrim
      params.highlight = "1"      // request backend to send *_html and highlights
    }

    // backend expects snake_case for this filter
    if (usedInFoods) params.used_in_foods = "true"

    const res = await axios.get(`${BASE}/api/ingredients`, { params })
    return res.data
  } catch (err) {
    console.error("getIngredients error:", err)
    // consistent empty shape with items[], not products[]
    return { count: 0, page: 1, page_count: 1, page_size: pageSize, items: [] }
  }
}

export async function getIngredientDetail(ingredientId) {
  try {
    const res = await axios.get(`${BASE}/api/ingredients/${ingredientId}`)
    return res.data
  } catch (err) {
    console.error("getIngredientDetail error:", err)
    return null
  }
}
