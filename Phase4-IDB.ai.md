### AI Report - Phase 4

### Summary of AI Interactions
- **Tools used**: ChatGPT, Claude 
- **Debugging help**:
  - **D3.js Rendering**: AI was crucial in debugging D3.js "enter/update/exit" patterns within React `useEffect` hooks. We struggled with charts duplicating themselves on re-renders; AI suggested clearing the SVG (`d3.select(ref).html("")`) before appending new elements.
  - **Provider API Integration**: We faced issues where the provider API (GreenSight) would only return the first 50 results. AI helped write the `fetchAllPages` loop to handle pagination automatically.
- **Conceptual clarification**:
  - **Scale Logic**: AI explained the difference between `d3.scaleBand` (for categorical bars) and `d3.scaleLinear` (for continuous axes), which helped us fix the axes on our Bubble Chart.
- **Code improvement**:
  - **Grouping Small Values**: For the Donut chart, AI suggested grouping brands with small percentages into an "All Other Brands" category to prevent the chart from becoming unreadable.

### Reflection on Use
- **Specific improvements**:
  - The `fetchAllPages` utility function allows us to visualize *all* provider data, not just a snapshot, making our insights statistically valid.
  - The "All Other" grouping logic in the backend made the Donut chart actually usable UI-wise.
- **How I decided what to keep or ignore**:
  - AI suggested using a high-level library like Recharts initially. We ignored this because the assignment (and our desire for custom animations) favored D3.js, even though it was harder.
- **Incorrect/misleading suggestions**:
  - AI initially suggested querying the provider API in parallel without checking for rate limits. We detected this might be risky and decided to keep the requests sequential or batched safely to avoid 429 errors.

### Evidence of Independent Work

- **Before (Handling Provider Pagination)**
```javascript
// We were only getting the first page
const response = await fetch(`${API_BASE}/community`);
const data = await response.json();
setCommunityData(data.data);
```

- **After (AI-Assisted Loop)**
```javascript
// Implemented a loop to fetch all pages based on 'totalPages'
const fetchAllPages = async (endpoint) => {
  let allData = [];
  let page = 1;
  // ... loop while page <= totalPages ...
  return allData;
};
```

- **What I learned**:
  I learned that APIs often paginate data to save bandwidth, and if you want to visualize a complete dataset (like a distribution map), you cannot rely on the default response; you must iterate through the pagination metadata to reconstruct the full dataset client-side.

### Integrity Statement
"I confirm that the AI was used only as a helper (explainer, debugger, reviewer) and not as a code generator. All code submitted is my own work."

