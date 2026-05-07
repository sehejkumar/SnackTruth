//This will contain a current placehold for the sorting by various filters and dearching as well
import React from "react";
import {SearchIcon, ChevronDownIcon} from './icons'

const FilterAndSortPlaceholder = ()=> (
    <div className="flex w-full items-center justify-center gap-4">
        <div className="relative w-full max-w-xs">
            <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                <SearchIcon />
            </div>
            <input
                type="text"
                placeholder="Search..."
                className="w-full pl-10 pr-4 py-2 border rounded-lg focus:ring-green-500 focus:border-green-500 transition"
                disabled
                title="Search functionality (Phase 3)"
            />
        </div>
        <div className="relative">
            <button
                className="bg-white border rounded-lg px-4 py-2 flex items-center gap-2 text-gray-500 cursor-not-allowed"
                disabled
                title="Sorting/Filtering (Phase 3)"
            >
                <span>Sort By...</span>
                <ChevronDownIcon />
            </button>
        </div>
    </div>
)

export default FilterAndSortPlaceholder;