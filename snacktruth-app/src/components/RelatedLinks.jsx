import React from "react"
import { Link } from "react-router-dom"

const RelatedLinks = ({ title, items = [], path, showImages = false }) => {
    // Don't render if there are no items
    if (!items || items.length === 0) {
        return null
    }

    // Additional safety: filter out any undefined or invalid items
    // Must have a valid id and at least attempt to have a name (even if null, we'll show the ID)
    const validItems = items.filter(item => item && (item.id || item.id === 0))

    if (validItems.length === 0) {
        return null
    }

    return (
        <div className="bg-white p-6 rounded-lg shadow-md">
            <h3 className="text-xl font-bold text-gray-800 mb-4">{title}</h3>
            <div className="space-y-3">
                {validItems.map(item => (
                    <Link
                        key={item.id}
                        to={`/${path}/${item.id}`} // React Router path
                        className="flex items-center gap-3 w-full text-left text-green-600 hover:bg-gray-50 p-2 rounded transition"
                    >
                        {showImages && (item.media?.logoPhoto || item.media?.logo_photo || item.media?.image || item.media?.photo) && (
                            <img
                                src={item.media.logoPhoto || item.media.logo_photo || item.media.image || item.media.photo}
                                alt={item.name}
                                className="w-10 h-10 object-contain rounded flex-shrink-0"
                            />
                        )}
                        <span className="hover:underline">{item.name || `Ingredient #${item.id}`}</span>
                    </Link>
                ))}
            </div>
        </div>
    )
}

export default RelatedLinks
