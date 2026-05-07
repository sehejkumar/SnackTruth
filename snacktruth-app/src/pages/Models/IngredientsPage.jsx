import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getIngredients } from "../../services/ingredient";
import ModelPage from "../../components/ModelPageLayout";
import FilterSort from "../../components/FilterAndSort";
import Pagination from "../../components/Pagination";
import HighlightedText from "../../components/HighlightedText";
import { firstHighlightHTML } from "../../utils/highlights";

const IngredientsPage = () => {
  const [currIngredients, setCurrIngredients] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [pageCount, setPageCount] = useState(1);
  const [total, setTotal] = useState(0);
  const pageSize = 24;

  // --- 1. Define Initial Filters ---
  const initialFilters = {
    q: "",
    usedInFoods: false,
    sortBy: "", // Starts empty for "Choose Filter"
    sortOrder: "asc",
  };

  const [filters, setFilters] = useState(initialFilters);

  // --- 2. Check if any filter is active ---
  const isFiltered = 
    filters.q !== "" || 
    filters.usedInFoods !== false || 
    filters.sortBy !== "" || 
    filters.sortOrder !== "asc";

  // --- 3. Clear Handler ---
  const clearFilters = () => {
    setFilters(initialFilters);
  };

  useEffect(() => {
    let cancelled = false;
    async function fetchIngredientData() {
      setLoading(true);
      try {
        const res = await getIngredients({
          q: filters.q,
          page,
          pageSize,
          usedInFoods: filters.usedInFoods,
          sortBy: filters.sortBy,
          sortOrder: filters.sortOrder,
        });
        if (cancelled) return;
        setCurrIngredients(res.items || []);
        setPageCount(res.page_count || 1);
        setTotal(res.count || 0);
      } catch {
        if (!cancelled) setError("Failed to load ingredients");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    fetchIngredientData();
    return () => { cancelled = true; };
  }, [page, filters]);

  useEffect(() => {
    setPage(1);
  }, [filters.q, filters.usedInFoods, filters.sortBy, filters.sortOrder]);

  return (
    <ModelPage
      title="Ingredients"
      totalInstances={total}
      placeholderControls={
        <div className="mb-8 flex flex-col items-center gap-4">
          
          {/* Filter Component */}
          <div className="w-full">
            <FilterSort filters={filters} onChange={setFilters} modelType="ingredients" />
          </div>

          {/* Clear Button */}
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
      {loading && <div className="p-6 text-gray-500">Loading ingredients...</div>}
      {error && <div className="p-6 text-red-600">{error}</div>}

      {currIngredients.map((item) => (
        <Link
          key={item.id}
          to={`/ingredients/${item.id}`}
          className="block group cursor-pointer bg-white rounded-xl border border-gray-200 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:shadow-lg hover:border-blue-300 flex flex-col h-full"
        >
          {/* Image Section */}
          <div className="bg-white rounded-t-xl overflow-hidden h-32 w-full relative p-4 flex justify-center items-center">
            <img
              src={item.media?.image || "/logo.jpg"}
              alt={item.name}
              className="max-h-full max-w-full object-contain"
              loading="lazy"
            />
          </div>

          <div className="px-3 pb-3 flex flex-col flex-grow">
            {/* Title */}
            <h3 className="text-sm font-bold text-gray-800 text-center line-clamp-2 h-10 leading-tight mb-1 group-hover:text-blue-600">
              <HighlightedText html={item.name_html} text={item.name} />
            </h3>

            {/* Matched snippet */}
            {item.highlights && (
              <p className="text-xs text-gray-500 mt-1 line-clamp-1 text-center mb-1">
                <span className="font-medium">Matched:</span>{" "}
                <HighlightedText html={firstHighlightHTML(item.highlights)} />
              </p>
            )}

            {/* Category Badge */}
            {(item.category_html || item.category) && (
               <div className="flex justify-center mb-2">
                 <span className="text-[10px] font-semibold bg-blue-50 text-blue-700 px-2 py-0.5 rounded-full border border-blue-100 truncate max-w-full">
                    <HighlightedText html={item.category_html} text={item.category} />
                 </span>
               </div>
            )}

            {/* Why Harmful / Effects - Compact Description */}
            {(item.why_harmful_html || item.whyHarmful) && (
              <div className="mb-2 text-center">
                <p className="text-[10px] font-bold text-red-600 uppercase tracking-wide mb-0.5">
                  Why Harmful
                </p>
                <p className="text-[11px] text-gray-500 line-clamp-2 h-8 leading-tight">
                  <HighlightedText
                    html={item.why_harmful_html}
                    text={item.whyHarmful}
                  />
                </p>
              </div>
            )}

            {/* Info Box (Gray Background) */}
            <div className="bg-gray-50 rounded-lg p-2 mt-auto">
              <div className="flex flex-col gap-1 text-[11px] text-gray-600">
                
                {/* Use Case */}
                <div className="flex justify-between items-center border-b border-gray-100 pb-0.5 last:border-0">
                  <span className="text-gray-400 font-medium">Function</span>
                  <span className="font-bold text-gray-700 truncate max-w-[60%] text-right">
                    <HighlightedText
                      html={item.use_case_html || item.useCase_html}
                      text={item.useCase || "N/A"}
                    />
                  </span>
                </div>

                {/* Found In Foods Count */}
                <div className="flex justify-between items-center border-b border-gray-100 pb-0.5 last:border-0">
                  <span className="text-gray-400 font-medium">Foods Found In</span>
                  <span className="font-bold text-gray-700">
                    {Array.isArray(item.specificFoods) ? item.specificFoods.length : 0}
                  </span>
                </div>

                {/* Used By Brands Count */}
                <div className="flex justify-between items-center border-b border-gray-100 pb-0.5 last:border-0">
                  <span className="text-gray-400 font-medium">Brands Found In</span>
                  <span className="font-bold text-gray-700">
                    {Array.isArray(item.brands) ? item.brands.length : 0}
                  </span>
                </div>

              </div>
            </div>
          </div>
        </Link>
      ))}
    </ModelPage>
  );
};

export default IngredientsPage;