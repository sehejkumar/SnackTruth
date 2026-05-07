import React from "react"

const subtitles = {
  Brands: "All brands that use harmful ingredients, shows annual revenue, products sold, stores sold at, company logo, and ingredients used.",
  Foods: "All foods that contain harmful ingredients, shows ingredients/allergens, brands produced by, average price, and nutrition facts.",
  Ingredients: "List of known harmful ingredients, includes foods commonly found in, alternatives, effects, and brands that use them."
}

const ModelPageLayout = ({ title, totalInstances, children, placeholderControls, footer }) => (
  <div className="w-full px-6 py-4 min-h-screen flex flex-col">
    <div className="flex flex-col items-center text-center mb-4">
      <h1 className="text-3xl font-bold text-gray-800">{title}</h1>
      {subtitles[title] ? (
        <h3 className="text-red-800 text-sm mb-1">{subtitles[title]}</h3>
      ) : null}
      <p className="text-gray-500 text-xs mt-1">Total Number of Instances {totalInstances}</p>
    </div>

    {placeholderControls}

    <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 2xl:grid-cols-6 gap-4 items-stretch">
      {children}
    </div>

    {footer ? <div className="mt-6 w-full flex justify-center items-center">{footer}</div> : null}
  </div>
)

export default ModelPageLayout
