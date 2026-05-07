
export const firstHighlightHTML = (highlights) => {
  if (!highlights) return "";

  if (Array.isArray(highlights)) {
    return highlights[0] || "";
  }


  if (typeof highlights === "object") {
    const keys = Object.keys(highlights);
    if (keys.length > 0) {
      const firstField = highlights[keys[0]];
      if (Array.isArray(firstField)) {
        return firstField[0] || "";
      }
      return String(firstField); 
    }
  }

  return "";
};
