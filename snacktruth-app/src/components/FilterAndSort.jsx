import React, { useEffect, useState } from "react"
import { SearchIcon, ChevronDownIcon } from "./icons"
import { getBrands } from "../services/brand"
import { getIngredients } from "../services/ingredient"

const FilterAndSort = ({ filters = { q: "", sortBy: "", sortOrder: "asc" }, onChange, modelType = "foods" }) => {
  const [localQ, setLocalQ] = useState(filters.q || "")
  const [brands, setBrands] = useState([])
  const [ingredients, setIngredients] = useState([])
  const [showSortDropdown, setShowSortDropdown] = useState(false)

  const getSortOptions = () => {
    const defaultOption = [
        { value: "default", label: "Choose Filter", field: "", order: "" }
    ]

    const baseOptions = [
      { value: "name_asc", label: "Name (A-Z)", field: "name", order: "asc" },
      { value: "name_desc", label: "Name (Z-A)", field: "name", order: "desc" }
    ]

    let specificOptions = []

    if (modelType === "foods") {
      specificOptions = [
        { value: "calories_asc", label: "Calories (Low to High)", field: "calories", order: "asc" },
        { value: "calories_desc", label: "Calories (High to Low)", field: "calories", order: "desc" },
        { value: "harmful_count_asc", label: "Harmful Ingredients (Few to Many)", field: "harmful_count", order: "asc" },
        { value: "harmful_count_desc", label: "Harmful Ingredients (Many to Few)", field: "harmful_count", order: "desc" },
        { value: "id_asc", label: "ID (Asc)", field: "id", order: "asc" },
        { value: "id_desc", label: "ID (Desc)", field: "id", order: "desc" }
      ]
    } else if (modelType === "brands") {
      specificOptions = [
        { value: "food_count_asc", label: "Food Count (Low to High)", field: "food_count", order: "asc" },
        { value: "food_count_desc", label: "Food Count (High to Low)", field: "food_count", order: "desc" },
        { value: "harmful_count_asc", label: "Harmful Ingredients (Low to High)", field: "harmful_count", order: "asc" },
        { value: "harmful_count_desc", label: "Harmful Ingredients (High to Low)", field: "harmful_count", order: "desc" },
        { value: "headquarters_asc", label: "Headquarters (A-Z)", field: "headquarters", order: "asc" },
        { value: "headquarters_desc", label: "Headquarters (Z-A)", field: "headquarters", order: "desc" },
        { value: "id_asc", label: "ID (Asc)", field: "id", order: "asc" },
        { value: "id_desc", label: "ID (Desc)", field: "id", order: "desc" }
      ]
    } else if (modelType === "ingredients") {
      specificOptions = [
        { value: "commonality_desc", label: "Commonality", field: "commonality", order: "desc" },
        { value: "food_count_desc", label: "Used in Foods Count", field: "food_count", order: "desc" },
        { value: "brand_count_desc", label: "Used by Brands Count", field: "brand_count", order: "desc" }
      ]
    }

    return [...defaultOption, ...baseOptions, ...specificOptions]
  }

  const sortOptions = getSortOptions()

  const getCurrentSortLabel = () => {
    if (!filters.sortBy || filters.sortBy === "") return "Choose Filter";

    const currentSort = sortOptions.find(
      (opt) => opt.field === filters.sortBy && opt.order === filters.sortOrder
    )
    return currentSort ? currentSort.label : "Choose Filter"
  }

  useEffect(() => {
    let cancelled = false
    async function load() {
      try {
        const b = await getBrands({ page: 1, pageSize: 200 })
        const i = await getIngredients({ page: 1, pageSize: 200 })
        if (cancelled) return
        setBrands(b.items || b.products || b || [])
        setIngredients(i.items || i.products || i || [])
      } catch (e){
        console.error("Failed to load filter options", e)
      }
    }
    load()
    return () => {
      cancelled = true
    }
  }, [])


  useEffect(() => {
    setLocalQ(filters.q || "")
  }, [filters.q])

  useEffect(() => {
    const t = setTimeout(() => {
      if (onChange) {

        if (localQ !== filters.q) { 
            const next = { ...filters, q: localQ }
            if (localQ && localQ.trim()) next.highlight = "1"
            else delete next.highlight
            onChange(next)
        }
      }
    }, 300)
    return () => clearTimeout(t)

  }, [localQ])

  function handleSortChange(sortValue) {
    if (sortValue === "default") return; 

    const selectedSort = sortOptions.find((opt) => opt.value === sortValue)
    if (selectedSort && onChange) {
      const next = {
        ...filters,
        sortBy: selectedSort.field,
        sortOrder: selectedSort.order
      }
      if (localQ && localQ.trim()) next.highlight = "1"
      onChange(next)
    }
    setShowSortDropdown(false)
  }

  function handleHasHarmfulChange(e) {
    const value = e.target.checked
    if (onChange) {
      const next = { ...filters, hasHarmful: value }
      if (localQ && localQ.trim()) next.highlight = "1"
      onChange(next)
    }
  }

  return (
    <div className="flex w-full items-center justify-center gap-4 flex-wrap">
      <div className="relative w-full max-w-xs">
        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
          <SearchIcon />
        </div>
        <input
          type="text"
          value={localQ}
          onChange={(e) => setLocalQ(e.target.value)}
          placeholder={`Search ${modelType}...`}

          className="w-full pl-10 pr-10 py-2 border rounded-lg focus:ring-green-500 focus:border-green-500 transition"
        />
        

        {localQ && (
            <button
                onClick={() => setLocalQ("")}
                className="absolute inset-y-0 right-0 pr-3 flex items-center text-gray-400 hover:text-gray-600 transition-colors"
            >
                <span className="text-xs font-bold bg-gray-200 rounded-full w-5 h-5 flex items-center justify-center hover:bg-gray-300">✕</span>
            </button>
        )}
      </div>

      {modelType !== "ingredients" && (
        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            id="hasHarmful"
            checked={filters.hasHarmful || false}
            onChange={handleHasHarmfulChange}
            className="w-4 h-4 rounded cursor-pointer"
          />
          <label htmlFor="hasHarmful" className="text-sm text-gray-700 cursor-pointer">
            Has Harmful
          </label>
        </div>
      )}

      {modelType === "ingredients" && (
        <div className="flex items-center gap-2">
          <input
            type="checkbox"
            id="usedInFoods"
            checked={filters.usedInFoods || false}
            onChange={(e) => {
              if (onChange) {
                const next = { ...filters, usedInFoods: e.target.checked }
                if (localQ && localQ.trim()) next.highlight = "1"
                onChange(next)
              }
            }}
            className="w-4 h-4 rounded cursor-pointer"
          />
          <label htmlFor="usedInFoods" className="text-sm text-gray-700 cursor-pointer">
            Used In Foods
          </label>
        </div>
      )}

      <div className="relative">
        <button
          onClick={() => setShowSortDropdown(!showSortDropdown)}
          className="bg-white border rounded-lg px-4 py-2 flex items-center gap-2 text-gray-700 hover:bg-gray-50 transition-colors min-w-[160px] justify-between"
        >
          <span className="truncate text-sm">{getCurrentSortLabel()}</span>
          <ChevronDownIcon className={`transform transition-transform ${showSortDropdown ? "rotate-180" : ""}`} />
        </button>

        {showSortDropdown && (
          <div className="absolute top-full left-0 mt-1 w-64 bg-white border rounded-lg shadow-lg z-10 max-h-80 overflow-y-auto">
            {sortOptions.map((option) => (
              <button
                key={option.value}
                onClick={() => handleSortChange(option.value)}
                disabled={option.value === "default"}
                className={`w-full text-left px-4 py-2 text-sm transition-colors 
                  ${option.value === "default" 
                    ? "bg-gray-50 text-gray-400 cursor-default font-semibold border-b border-gray-100" 
                    : "hover:bg-green-50 text-gray-700"}
                  ${filters.sortBy === option.field && filters.sortOrder === option.order && option.value !== "default"
                    ? "bg-green-100 text-green-700" 
                    : ""
                  }`}
              >
                {option.label}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default FilterAndSort