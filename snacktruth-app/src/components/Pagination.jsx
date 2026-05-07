import React from "react"

const Pagination = ({ page = 1, pageCount = 1, onPageChange }) => {
    const canPrev = page > 1
    const canNext = page < pageCount

    return (
        <div className="w-full flex items-center justify-center py-6">
            <div className="flex items-center gap-3">
                <button
                    onClick={() => onPageChange(1)}
                    disabled={!canPrev}
                    className="px-3 py-1 rounded bg-gray-200 disabled:opacity-50"
                >
                    &laquo;
                    <span className="sr-only">First</span>
                </button>
                <button
                    onClick={() => canPrev && onPageChange(page - 1)}
                    disabled={!canPrev}
                    className="px-3 py-1 rounded bg-gray-200 disabled:opacity-50"
                >
                    &lsaquo;
                    <span className="sr-only">Prev</span>
                </button>
                <span className="text-sm text-gray-600">Page {page} of {pageCount}</span>
                <button
                    onClick={() => canNext && onPageChange(page + 1)}
                    disabled={!canNext}
                    className="px-3 py-1 rounded bg-gray-200 disabled:opacity-50"
                >
                    &rsaquo;
                    <span className="sr-only">Next</span>
                </button>
                <button
                    onClick={() => onPageChange(pageCount)}
                    disabled={!canNext}
                    className="px-3 py-1 rounded bg-gray-200 disabled:opacity-50"
                >
                    &raquo;
                    <span className="sr-only">Last</span>
                </button>
            </div>
        </div>
    )
}

export default Pagination


