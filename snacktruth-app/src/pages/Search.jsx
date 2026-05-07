import React, { useState, useMemo } from "react";
import { Link } from "react-router-dom";

const API_BASE = import.meta.env.VITE_API_BASE || "/api";

function Highlighted({ html, text, className = "" }) {
  if (html) {
    return (
      <span
        className={className}
        dangerouslySetInnerHTML={{ __html: html }}
      />
    );
  }
  return <span className={className}>{text}</span>;
}

const Search = () => {
  const [q, setQ] = useState("");
  const [results, setResults] = useState({
    foods: [],
    brands: [],
    ingredients: [],
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [sortBy, setSortBy] = useState("best");

  const handleSubmit = async (e) => {
    e.preventDefault();
    const query = q.trim();
    if (!query) return;

    setLoading(true);
    setError(null);

    try {
      const params = new URLSearchParams({ q: query, highlight: "1" });
      const res = await fetch(`${API_BASE}/search?${params.toString()}`);

      if (!res.ok) {
        throw new Error(`Search failed: ${res.status}`);
      }

      const data = await res.json(); 

      setResults({
        foods: data.foods || [],
        brands: data.brands || [],
        ingredients: data.ingredients || [],
      });
    } catch (err) {
      setError(err.message || "Search failed");
      setResults({ foods: [], brands: [], ingredients: [] });
    } finally {
      setLoading(false);
    }
  };

  const sortList = (list) => {
    if (sortBy === "best") return list;
    const copy = [...list];
    copy.sort((a, b) => {
      const an = (a.cleanName || a.name || "").toLowerCase();
      const bn = (b.cleanName || b.name || "").toLowerCase();
      if (an < bn) return sortBy === "nameAsc" ? -1 : 1;
      if (an > bn) return sortBy === "nameAsc" ? 1 : -1;
      return 0;
    });
    return copy;
  };

  const foodsSorted = useMemo(() => sortList(results.foods), [results.foods, sortBy]);
  const brandsSorted = useMemo(() => sortList(results.brands), [results.brands, sortBy]);
  const ingredientsSorted = useMemo(
    () => sortList(results.ingredients),
    [results.ingredients, sortBy]
  );

  return (
    <div className="container mx-auto px-6 py-10 min-h-screen flex flex-col">
      {/* Header */}
      <div className="flex flex-col items-center text-center mb-6">
        <h1 className="text-4xl font-bold text-gray-800">Search</h1>
        <h3 className="text-red-800 mb-1">
          Search through all foods, brands, and ingredients.
        </h3>
      </div>

      {/* Search bar + sort */}
      <form
        onSubmit={handleSubmit}
        className="flex flex-col md:flex-row items-center gap-3 mb-6"
      >
        <input
          type="text"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search…"
          className="w-full md:flex-1 rounded-lg border border-gray-300 px-4 py-2 focus:outline-none focus:ring-2 focus:ring-green-500"
        />
        <button
          type="submit"
          className="rounded-lg px-4 py-2 bg-green-600 text-white font-semibold hover:bg-green-700 transition-colors"
        >
          Search
        </button>

        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="rounded-lg border border-gray-300 px-3 py-2 text-sm"
        >
          <option value="best">Sort by: Best match</option>
          <option value="nameAsc">Name A → Z</option>
          <option value="nameDesc">Name Z → A</option>
        </select>
      </form>

      {/* Status */}
      {loading && <p className="text-gray-600">Searching…</p>}
      {error && <p className="text-red-600">Error: {error}</p>}
      {!loading && !error && q.trim() && (
        <p className="mt-1 mb-4 text-sm text-gray-500 text-center">
          Showing results for “{q.trim()}”
        </p>
      )}

      {/* Results */}
      <div className="mt-4 grid gap-8 md:grid-cols-3">
        {/* FOODS COLUMN */}
        <section>
          <h2 className="text-xl font-semibold mb-2">
            Foods ({foodsSorted.length})
          </h2>
          {foodsSorted.length === 0 && (
            <p className="text-sm text-gray-500">No matching foods.</p>
          )}
          <ul className="space-y-3">
            {foodsSorted.map((f) => {
              const harmNames =
                f.harmfulIngredients ||
                f.harmfulIngredientNames ||
                f.harmful_ingredients ||
                [];
              const characteristics = f.characteristics || [];
              const nutrition = f.nutritional_value || {};
              const foodAttrs = f.food_attributes || [];
              const scores = f.scores || {};

              return (
                <li key={f.id}>
                  <Link
                    to={`/foods/${f.id}`}
                    className="block border border-gray-200 rounded-xl px-4 py-3 text-sm hover:shadow-md hover:border-green-400 transition h-full"
                  >
                    {/* Name */}
                    <div className="font-semibold text-gray-800 mb-1">
                      <Highlighted html={f.name_html} text={f.name} />
                    </div>

                    {/* Brand */}
                    {f.brandName && (
                      <div className="text-gray-600">
                        Brand:{" "}
                        <Highlighted
                          html={f.brand_name_html}
                          text={f.brandName}
                        />
                      </div>
                    )}

                    {/* Category & UPC */}
                    <div className="text-gray-500">
                      {f.category && (
                        <>
                          Category:{" "}
                          <Highlighted
                            html={f.category_html}
                            text={f.category}
                          />
                        </>
                      )}
                      {f.upc && (
                        <>
                          {f.category ? " · " : ""}
                          UPC:{" "}
                          <Highlighted
                            html={f.upc_html}
                            text={f.upc}
                          />
                        </>
                      )}
                    </div>

                    {/* Price + serving size */}
                    {(f.average_price || f.serving_size) && (
                      <div className="text-gray-500 text-xs mt-1">
                        {f.average_price && (
                          <>Avg price: ${Number(f.average_price).toFixed(2)} </>
                        )}
                        {f.serving_size &&
                          typeof f.serving_size === "object" &&
                          (f.serving_size.amount || f.serving_size.unit) && (
                            <>
                              {f.average_price ? " · " : ""}
                              Serving:{" "}
                              {f.serving_size.amount} {f.serving_size.unit}
                            </>
                          )}
                      </div>
                    )}

                    {/* Ingredients text (highlighted) */}
                    {(f.highlights && f.highlights.ingredients_text) ||
                    f.ingredients_text ? (
                      <div className="mt-1 text-xs text-gray-600 line-clamp-2">
                        {f.highlights && f.highlights.ingredients_text ? (
                          <span
                            dangerouslySetInnerHTML={{
                              __html: f.highlights.ingredients_text,
                            }}
                          />
                        ) : (
                          <span>{f.ingredients_text}</span>
                        )}
                      </div>
                    ) : null}

                    {/* Characteristics */}
                    {characteristics.length > 0 && (
                      <div className="mt-1 text-xs text-gray-600">
                        <span className="font-semibold">Characteristics:</span>{" "}
                        {characteristics.join(", ")}
                      </div>
                    )}

                    {/* Nutrition + scores (compact) */}
                    {(Object.keys(nutrition).length > 0 ||
                      Object.keys(scores).length > 0) && (
                      <div className="mt-1 text-xs text-gray-600">
                        {Object.keys(nutrition).length > 0 && (
                          <>
                            <span className="font-semibold">
                              Key nutrition:
                            </span>{" "}
                            {Object.entries(nutrition)
                              .slice(0, 3)
                              .map(([k, v]) => `${k}: ${v}`)
                              .join(", ")}
                          </>
                        )}
                        {Object.keys(scores).length > 0 && (
                          <>
                            {Object.keys(nutrition).length > 0 ? " · " : ""}
                            <span className="font-semibold">Scores:</span>{" "}
                            {Object.entries(scores)
                              .slice(0, 2)
                              .map(([k, v]) => `${k}: ${v}`)
                              .join(", ")}
                          </>
                        )}
                      </div>
                    )}

                    {/* Harmful ingredients list */}
                    {harmNames && harmNames.length > 0 && (
                      <div className="mt-1 text-xs text-red-700">
                        <span className="font-semibold">
                          Harmful ingredients:
                        </span>{" "}
                        {harmNames
                          .slice(0, 4)
                          .map((h) =>
                            typeof h === "string" ? h : h.name || ""
                          )
                          .filter(Boolean)
                          .join(", ")}
                        {harmNames.length > 4 && "…"}
                      </div>
                    )}

                    {/* Food attributes tags */}
                    {foodAttrs.length > 0 && (
                      <div className="mt-1 flex flex-wrap gap-1">
                        {foodAttrs.slice(0, 6).map((tag, idx) => (
                          <span
                            key={idx}
                            className="inline-block rounded-full border border-green-300 px-2 py-0.5 text-[10px] text-green-800 bg-green-50"
                          >
                            {String(tag)}
                          </span>
                        ))}
                      </div>
                    )}
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>

        {/* BRANDS COLUMN */}
        <section>
          <h2 className="text-xl font-semibold mb-2">
            Brands ({brandsSorted.length})
          </h2>
          {brandsSorted.length === 0 && (
            <p className="text-sm text-gray-500">No matching brands.</p>
          )}
          <ul className="space-y-3">
            {brandsSorted.map((b) => {
              const products = b.productsSold || [];
              const socials = b.socialLinks || b.socials || {};
              return (
                <li key={b.id}>
                  <Link
                    to={`/brands/${b.id}`}
                    className="block border border-gray-200 rounded-xl px-4 py-3 text-sm hover:shadow-md hover:border-green-400 transition h-full"
                  >
                    {/* Name */}
                    <div className="font-semibold text-gray-800 mb-1">
                      <Highlighted html={b.name_html} text={b.name} />
                    </div>

                    {/* Founded + HQ + parent company */}
                    <div className="text-gray-500 text-xs">
                      {b.founded && (
                        <>
                          Founded: {b.founded}
                          {" · "}
                        </>
                      )}
                      {b.headquarters && (
                        <>
                          HQ:{" "}
                          <Highlighted
                            html={b.headquarters_html}
                            text={b.headquarters}
                          />
                        </>
                      )}
                    </div>
                    {b.parentCompany && (
                      <div className="text-gray-500 text-xs">
                        Parent:{" "}
                        <Highlighted
                          html={b.parent_company_html}
                          text={b.parentCompany}
                        />
                      </div>
                    )}

                    {/* Description (with highlight) */}
                    {(b.highlights && b.highlights.description) ||
                    b.description ? (
                      <div className="mt-1 text-xs text-gray-600 line-clamp-3">
                        {b.highlights && b.highlights.description ? (
                          <span
                            dangerouslySetInnerHTML={{
                              __html: b.highlights.description,
                            }}
                          />
                        ) : (
                          <span>{b.description}</span>
                        )}
                      </div>
                    ) : null}

                    {/* Products sold */}
                    {products.length > 0 && (
                      <div className="mt-1 text-xs text-gray-600">
                        <span className="font-semibold">Products:</span>{" "}
                        {products.slice(0, 4).join(", ")}
                        {products.length > 4 && "…"}
                      </div>
                    )}

                    {/* Social links (compact) */}
                    {socials && Object.keys(socials).length > 0 && (
                      <div className="mt-1 flex flex-wrap gap-1">
                        {Object.keys(socials).slice(0, 4).map((key) => (
                          <span
                            key={key}
                            className="inline-block rounded-full border border-blue-300 px-2 py-0.5 text-[10px] text-blue-800 bg-blue-50"
                          >
                            {key}
                          </span>
                        ))}
                      </div>
                    )}
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>

        {/* INGREDIENTS COLUMN */}
        <section>
          <h2 className="text-xl font-semibold mb-2">
            Ingredients ({ingredientsSorted.length})
          </h2>
          {ingredientsSorted.length === 0 && (
            <p className="text-sm text-gray-500">No matching ingredients.</p>
          )}
          <ul className="space-y-3">
            {ingredientsSorted.map((ing) => {
              const hl = ing.highlights || {};
              const alternatives = ing.alternatives || [];
              const specificFoods = ing.specificFoods || ing.specific_foods || [];
              const brands = ing.brands || [];
              const useCase =
                ing.useCase || ing.use_case || (hl.use_case && null);
              const whyHarmful =
                ing.whyHarmful || ing.why_harmful || (hl.why_harmful && null);

              // choose a main highlighted snippet in priority order:
              const mainSnippetHtml =
                hl.use_case ||
                hl.why_harmful ||
                hl.description ||
                hl.specific_foods ||
                null;

              return (
                <li key={ing.id}>
                  <Link
                    to={`/ingredients/${ing.id}`}
                    className="block border border-gray-200 rounded-xl px-4 py-3 text-sm hover:shadow-md hover:border-green-400 transition h-full"
                  >
                    {/* Name */}
                    <div className="font-semibold text-gray-800 mb-1">
                      <Highlighted
                        html={ing.name_html}
                        text={ing.cleanName || ing.name}
                      />
                    </div>

                    {/* Category */}
                    {ing.category && (
                      <div className="text-gray-500 text-xs">
                        Category:{" "}
                        <Highlighted
                          html={ing.category_html}
                          text={ing.category}
                        />
                      </div>
                    )}

                    {/* Main highlighted snippet (Use case / why harmful / description / specific foods) */}
                    {mainSnippetHtml && (
                      <div className="mt-1 text-xs text-gray-700 line-clamp-3">
                        <span
                          dangerouslySetInnerHTML={{
                            __html: mainSnippetHtml,
                          }}
                        />
                      </div>
                    )}

                    {/* If no highlight snippet, show plain use case / why harmful */}
                    {!mainSnippetHtml && (useCase || whyHarmful) && (
                      <div className="mt-1 text-xs text-gray-700 line-clamp-3">
                        {useCase && (
                          <>
                            <span className="font-semibold">Use case:</span>{" "}
                            {useCase}
                            {whyHarmful ? " · " : ""}
                          </>
                        )}
                        {whyHarmful && (
                          <>
                            <span className="font-semibold">Why harmful:</span>{" "}
                            {whyHarmful}
                          </>
                        )}
                      </div>
                    )}

                    {/* Where produced + overconsumption */}
                    {(ing.whereProduced || ing.overconsumption) && (
                      <div className="mt-1 text-xs text-gray-600 line-clamp-2">
                        {ing.whereProduced && (
                          <>
                            <span className="font-semibold">
                              Where produced:
                            </span>{" "}
                            {ing.whereProduced}
                          </>
                        )}
                        {ing.overconsumption && (
                          <>
                            {ing.whereProduced ? " · " : ""}
                            <span className="font-semibold">
                              Overconsumption:
                            </span>{" "}
                            {ing.overconsumption}
                          </>
                        )}
                      </div>
                    )}

                    {/* Alternatives */}
                    {alternatives.length > 0 && (
                      <div className="mt-1 text-xs text-gray-600">
                        <span className="font-semibold">Alternatives:</span>{" "}
                        {alternatives
                          .slice(0, 4)
                          .map((a) => (typeof a === "string" ? a : a.name || ""))
                          .filter(Boolean)
                          .join(", ")}
                        {alternatives.length > 4 && "…"}
                      </div>
                    )}

                    {/* Found in / used by counts (if arrays present) */}
                    {(specificFoods.length > 0 || brands.length > 0) && (
                      <div className="mt-1 text-xs text-gray-600">
                        {specificFoods.length > 0 && (
                          <>
                            <span className="font-semibold">Found in:</span>{" "}
                            {specificFoods.length} foods{" "}
                          </>
                        )}
                        {brands.length > 0 && (
                          <>
                            {specificFoods.length > 0 ? "· " : ""}
                            <span className="font-semibold">Used by:</span>{" "}
                            {brands.length} brands
                          </>
                        )}
                      </div>
                    )}
                  </Link>
                </li>
              );
            })}
          </ul>
        </section>
      </div>
    </div>
  );
};

export default Search;
