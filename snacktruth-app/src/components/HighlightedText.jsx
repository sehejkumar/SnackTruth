import React from "react";

// Renders highlighted HTML when provided, otherwise falls back to plain text.
export default function HighlightedText({ html, text, className }) {
  if (html) {
    return (
      <span
        className={className}
        dangerouslySetInnerHTML={{ __html: html }}
      />
    );
  }
  // <- Fallback so titles/descriptions still render when no highlight exists
  return <span className={className}>{text ?? ""}</span>;
}
