import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getFoods } from "../../services/food";
import ModelPage from "../../components/ModelPageLayout";
import FilterAndSort from "../../components/FilterAndSort";
import Pagination from "../../components/Pagination";
import HighlightedText from "../../components/HighlightedText";
import { firstHighlightHTML } from "../../utils/highlights";

const FoodsPage = () => {
  const [currFoods, setCurrFoods] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [pageCount, setPageCount] = useState(1);
  const [total, setTotal] = useState(0);
  const pageSize = 24;

  // --- 1. Define Initial Filters ---
  const initialFilters = {
    q: "", 
    brand: "", 
    harmful: "",
    hasHarmful: false, 
    sortBy: "", 
    sortOrder: "asc"
  };

  const [filters, setFilters] = useState(initialFilters);

  // --- 2. Check if any filter is active ---
  const isFiltered = 
    filters.q !== "" || 
    filters.brand !== "" || 
    filters.harmful !== "" || 
    filters.hasHarmful !== false || 
    filters.sortBy !== "" || 
    filters.sortOrder !== "asc";

  // --- 3. Clear Handler ---
  const clearFilters = () => {
    setFilters(initialFilters);
  };

  useEffect(() => {
    let cancelled = false;
    async function loadPage() {
      setLoading(true);
      try {
        const res = await getFoods({
          q: filters.q,
          brand: filters.brand,
          harmful: filters.harmful,
          hasHarmful: filters.hasHarmful,
          page,
          pageSize,
          sortBy: filters.sortBy,
          sortOrder: filters.sortOrder
        });
        if (cancelled) return;
        setCurrFoods(res.items || res.products || []);
        setPageCount(res.page_count || res.pages || 1);
        setTotal(res.count || res.total || 0);
      } catch {
        if (!cancelled) setError("Failed to load foods");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadPage();
    return () => { cancelled = true; };
  }, [page, filters]);

  useEffect(() => {
    setPage(1);
  }, [filters.q, filters.brand, filters.harmful, filters.hasHarmful, filters.sortBy, filters.sortOrder]);

  // --- Helper: Get Color for NOVA Score ---
  const getNovaColor = (score) => {
    if (!score) return "bg-gray-100 text-gray-500 border-gray-200"; // N/A (Gray)
    if (score === 1) return "bg-green-100 text-green-700 border-green-200";
    if (score === 2) return "bg-yellow-100 text-yellow-700 border-yellow-200";
    if (score === 3) return "bg-orange-100 text-orange-700 border-orange-200";
    if (score === 4) return "bg-red-100 text-red-700 border-red-200";
    return "bg-gray-100 text-gray-500 border-gray-200";
  };

  // --- Helper: Get Color for Nutri-Score ---
  const getNutriColor = (grade) => {
    if (!grade || grade === 'unknown') return "bg-gray-100 text-gray-500 border-gray-200"; // N/A (Gray)
    const g = grade.toLowerCase();
    if (g === 'a') return "bg-green-100 text-green-700 border-green-200";
    if (g === 'b') return "bg-teal-100 text-teal-700 border-teal-200";
    if (g === 'c') return "bg-yellow-100 text-yellow-700 border-yellow-200";
    if (g === 'd') return "bg-orange-100 text-orange-700 border-orange-200";
    if (g === 'e') return "bg-red-100 text-red-700 border-red-200";
    return "bg-gray-100 text-gray-500 border-gray-200";
  };

  return (
    <ModelPage
      title="Foods"
      totalInstances={total}
      placeholderControls={
        <div className="mb-8 flex flex-col items-center gap-4">
          {/* Filter Component */}
          <div className="w-full">
            <FilterAndSort filters={filters} onChange={setFilters} />
          </div>

          {/* Clear Button - Only shows if filters are active */}
          {isFiltered && (
            <button
              onClick={clearFilters}
              className="px-4 py-1.5 bg-blue-600 text-white text-sm font-semibold rounded-full shadow-md hover:bg-blue-700 hover:shadow-lg transition-all transform hover:-translate-y-0.5 flex items-center gap-2"
            >
              <span>Clear Filters</span>
              <span className="text-xs font-bold">✕</span>
            </button>
          )}
        </div>
      }
      footer={<Pagination page={page} pageCount={pageCount} onPageChange={setPage} />}
    >
      {loading && <div className="p-6 text-gray-500">Loading foods...</div>}
      {error && <div className="p-6 text-red-600">{error}</div>}

      {currFoods.map((currFood) => (
        <Link
          key={currFood.id}
          to={`/foods/${currFood.id}`}
          className="block group cursor-pointer bg-white rounded-xl border border-gray-200 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:shadow-lg hover:border-blue-300 flex flex-col h-full"
        >
          <div className="bg-white rounded-t-xl overflow-hidden h-32 w-full relative p-4 flex justify-center items-center">
            <img
              src={currFood.media?.photo || "/logo.jpg"}
              alt={currFood.name}
              className="max-h-full max-w-full object-contain"
              loading="lazy"
            />
          </div>

          <div className="px-3 pb-3 flex flex-col flex-grow">
            {/* Title */}
            <h3 className="text-sm font-bold text-gray-800 text-center line-clamp-2 h-10 leading-tight mb-1 group-hover:text-blue-600">
              <HighlightedText html={currFood.name_html} text={currFood.name} />
            </h3>

            {/* Badges - Centered with Color Logic and N/A support */}
            <div className="flex justify-center gap-2 mb-2">
              {/* NOVA Badge */}
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md border ${getNovaColor(currFood.scores?.nova_group)}`}>
                NOVA {currFood.scores?.nova_group || "N/A"}
              </span>

              {/* Nutri-Score Badge */}
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded-md border ${getNutriColor(currFood.scores?.nutriscore_grade)}`}>
                NUTRI {currFood.scores?.nutriscore_grade && currFood.scores.nutriscore_grade !== 'unknown' 
                  ? currFood.scores.nutriscore_grade.toUpperCase() 
                  : "N/A"}
              </span>
            </div>

            {/* Matched snippet */}
            {currFood.highlights && (
              <p className="text-xs text-gray-500 mt-1 line-clamp-1">
                <span className="font-medium">Matched:</span>{" "}
                <HighlightedText html={firstHighlightHTML(currFood.highlights)} />
              </p>
            )}

            {!!currFood.ingredients_text_html && (
              <p className="text-gray-500 text-sm mb-2">
                <HighlightedText
                  html={currFood.ingredients_text_html}
                  text={currFood.ingredients_text}
                />
              </p>
            )}

            {/* Nutrition Grid Box */}
            <div className="bg-gray-50 rounded-lg p-2 mt-auto">
              <div className="grid grid-cols-2 gap-y-1 gap-x-2 text-[11px] text-gray-600">
                {(() => {
                  const nv = currFood.nutritional_value || {};
                  // Helper for Value/Label styling
                  const Stat = ({ label, val, unit }) => (
                    <div className="flex justify-between items-center border-b border-gray-100 last:border-0 pb-0.5">
                      <span className="text-gray-400 font-medium">{label}</span>
                      <span className="font-bold text-gray-700">{val !== undefined && val !== null ? `${val}${unit}` : "-"}</span>
                    </div>
                  );
                  
                  return (
                    <>
                      <Stat label="Calories" val={nv.energy_kcal} unit=" kcal" />
                      <Stat label="Fat" val={nv.fat_g} unit=" g" />
                      <Stat label="Carbs" val={nv.carbohydrates_g} unit=" g" />
                      <Stat label="Protein" val={nv.proteins_g} unit=" g" />
                    </>
                  );
                })()}
              </div>

               {/* Harmful Section */}
              <div className="mt-2 pt-2 border-t border-gray-200">
                {(() => {
                    const hasHarmful = Array.isArray(currFood.harmful_ingredients) && currFood.harmful_ingredients.length > 0;
                    if (hasHarmful) {
                      const names = currFood.harmful_ingredients
                        .map(h => h.name || h.ingredient?.name)
                        .filter(Boolean);
                      
                      return (
                        <div className="text-center">
                          <p className="text-[10px] font-bold text-red-600 mb-0.5 uppercase tracking-wide">Contains Harmful</p>
                          <p className="text-[10px] leading-tight text-red-800 line-clamp-1">
                            {names.join(", ")}
                          </p>
                        </div>
                      )
                    }
                    return (
                        <div className="text-center">
                           <p className="text-[10px] font-bold text-green-600 uppercase tracking-wide">No Harmful Found</p>
                        </div>
                    );
                })()}
              </div>
            </div>

          </div>
        </Link>
      ))}
    </ModelPage>
  );
};

export default FoodsPage;