import axios from "axios"

const BASE = import.meta.env.VITE_BACKEND_BASE ?? ""

export async function getBrands({
  q = "",
  page = 1,
  pageSize = 24,
  hasHarmful = false,
  sortBy = "name",
  sortOrder = "asc",
} = {}) {
  try {
    const params = { page, per_page: pageSize, sort_by: sortBy || "name", sort_order: sortOrder }

    const qTrim = (q || "").trim()
    if (qTrim) {
      params.q = qTrim
      params.highlight = "1"            
    }

    if (hasHarmful) params.has_harmful = "true"

    const res = await axios.get(`${BASE}/api/brands`, { params })
    return res.data
  } catch (err) {
    console.error("getBrands error:", err)
    return { items: [], page: 1, pages: 1, total: 0 }
  }
}

export async function getBrandDetail(brandId) {
  try {
    const res = await axios.get(`${BASE}/api/brands/${brandId}`)
  return res.data
  } catch (err) {
    console.error("getBrandDetail error:", err)
    return null
  }
}

export async function getBrandByName(name) {
  try {
    const res = await axios.get(`${BASE}/api/brands/${encodeURIComponent(name)}`)
    return res.data
  } catch (err) {
    console.error('getBrandByName error:', err)
    return null
  }
}
