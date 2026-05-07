import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getBrands } from "../../services/brand";
import ModelPage from "../../components/ModelPageLayout";
import FilterSort from "../../components/FilterAndSort";
import Pagination from "../../components/Pagination";
import HighlightedText from "../../components/HighlightedText";
import { firstHighlightHTML } from "../../utils/highlights";

const BrandsPage = () => {
  const [currBrands, setCurrBrands] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [pageCount, setPageCount] = useState(1);
  const [total, setTotal] = useState(0);
  const pageSize = 24;

  // Initial state constant for easy reset
  const initialFilters = {
    q: "",
    hasHarmful: false,
    sortBy: "",
    sortOrder: "asc",
  };

  // search/filter/sort state
  const [filters, setFilters] = useState(initialFilters);

  // --- Logic to check if any filter is active ---
  const isFiltered = 
    filters.q !== "" || 
    filters.hasHarmful !== false || 
    filters.sortBy !== "" || 
    filters.sortOrder !== "asc";

  // --- Clear Button Handler ---
  const clearFilters = () => {
    setFilters(initialFilters);
  };

  useEffect(() => {
    let cancelled = false;
    async function loadBrands() {
      setLoading(true);
      try {
        const res = await getBrands({
          q: filters.q,
          page,
          pageSize,
          hasHarmful: filters.hasHarmful,
          sortBy: filters.sortBy,
          sortOrder: filters.sortOrder,
        });
        if (cancelled) return;
        setCurrBrands(res.items || []);
        setPageCount(res.page_count || res.pages || 1);
        setTotal(res.count || res.total || 0);
      } catch {
        if (!cancelled) setError("Failed to load brands");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadBrands();
    return () => {
      cancelled = true;
    };
  }, [page, filters]);

  // reset to page 1 when filters change
  useEffect(() => {
    setPage(1);
  }, [filters.q, filters.hasHarmful, filters.sortBy, filters.sortOrder]);

  return (
    <ModelPage
      title="Brands"
      totalInstances={total}
      placeholderControls={
        <div className="mb-8 flex flex-col items-center gap-4">
          
          {/* Filter Component */}
          <div className="w-full">
            <FilterSort 
                filters={filters} 
                onChange={setFilters} 
                modelType="brands"

            />
          </div>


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
      {loading && <div className="p-6 text-gray-500">Loading brands...</div>}
      {error && <div className="p-6 text-red-600">{error}</div>}

      {currBrands.map((currBrand) => (
        <Link
          key={currBrand.id}
          to={`/brands/${currBrand.id}`}
          className="block group cursor-pointer bg-white rounded-xl border border-gray-200 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:shadow-lg hover:border-blue-300 flex flex-col h-full"
        >
          {/* Image Section - Standardized Height */}
          <div className="bg-white rounded-t-xl overflow-hidden h-32 w-full relative p-4 flex justify-center items-center">
            <img
              src={currBrand.media?.logoPhoto || "/logo.jpg"}
              alt={currBrand.name}
              className="max-h-full max-w-full object-contain"
              loading="lazy"
            />
          </div>

          <div className="px-3 pb-3 flex flex-col flex-grow">
            {/* Name */}
            <h3 className="text-sm font-bold text-gray-800 text-center line-clamp-2 h-10 leading-tight mb-1 group-hover:text-blue-600">
              <HighlightedText html={currBrand.name_html} text={currBrand.name} />
            </h3>

            {/* Description - Compacted */}
            <p className="text-xs text-gray-500 mb-2 line-clamp-2 text-center h-8">
              <HighlightedText
                html={currBrand.description_html}
                text={currBrand.description}
              />
            </p>

            {/* Matched snippet */}
            {currBrand.highlights && (
              <p className="text-xs text-gray-500 mt-1 line-clamp-1 text-center mb-1">
                <span className="font-medium">Matched:</span>{" "}
                <HighlightedText html={firstHighlightHTML(currBrand.highlights)} />
              </p>
            )}

            {/* Info Box (Gray Background) */}
            <div className="bg-gray-50 rounded-lg p-2 mt-auto">
              <div className="flex flex-col gap-1 text-[11px] text-gray-600">
                {/* Founded */}
                <div className="flex justify-between items-center border-b border-gray-100 pb-0.5 last:border-0">
                  <span className="text-gray-400 font-medium">Founded</span>
                  <span className="font-bold text-gray-700 truncate max-w-[60%] text-right">
                    <HighlightedText
                      html={currBrand.founded_html}
                      text={currBrand.founded || "N/A"}
                    />
                  </span>
                </div>

                {/* Headquarters */}
                <div className="flex justify-between items-center border-b border-gray-100 pb-0.5 last:border-0">
                  <span className="text-gray-400 font-medium">HQ</span>
                  <span className="font-bold text-gray-700 truncate max-w-[60%] text-right" title={currBrand.headquarters}>
                    <HighlightedText
                      html={currBrand.headquarters_html}
                      text={currBrand.headquarters || "N/A"}
                    />
                  </span>
                </div>

                {/* Parent Company */}
                <div className="flex justify-between items-center border-b border-gray-100 pb-0.5 last:border-0">
                  <span className="text-gray-400 font-medium">Parent</span>
                  <span className="font-bold text-gray-700 truncate max-w-[60%] text-right" title={currBrand.parentCompany}>
                    <HighlightedText
                      html={currBrand.parent_company_html}
                      text={currBrand.parentCompany || "N/A"}
                    />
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

export default BrandsPage;