import axios from "axios"

const BASE = import.meta.env.VITE_BACKEND_BASE ?? ""

export async function fetchFoods({ q = "", pageSize = 24, pages } = {}) {
  try {
    const body = { q, page_size: pageSize }
    if (typeof pages === "number") body.pages = pages
    const res = await axios.post(`${BASE}/api/off/foods`, body)
    return res.data
  } catch (err) {
    console.error("fetchFoods error:", err)
    return []
  }
}

export async function getFoods({
  q = "",
  brand = "",
  harmful = "",
  hasHarmful = false,
  page = 1,
  pageSize = 24,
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
      params.highlight = "1"           
    }

    if (hasHarmful) params.has_harmful = "true"

    if (brand) {
      const asInt = Number(brand)
      if (!Number.isNaN(asInt) && Number.isInteger(asInt)) params.brand_id = asInt
      else params.brand = brand
    }

    if (harmful) {
      params.ingredient = harmful
      params.harmful = harmful
    }

    if (typeof window !== "undefined" && window?.location?.hostname === "localhost") {
      console.debug("getFoods params ->", params)
    }

    const res = await axios.get(`${BASE}/api/foods`, { params })
    const data = res?.data ?? {}
    return {
      products: data.items ?? data.products ?? [],
      page_count: data.page_count ?? data.pages ?? 1,
      count: data.count ?? data.total ?? 0,
    }
  } catch (err) {
    console.error("getFoods error:", err)
    return { count: 0, page: 1, page_count: 1, page_size: pageSize, products: [] }
  }
}

export async function getFoodDetail(foodId) {
  try {
    const res = await axios.get(`${BASE}/api/foods/${foodId}`)
    return res.data
  } catch (err) {
    console.error("getFoodDetail error:", err)
    return null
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




