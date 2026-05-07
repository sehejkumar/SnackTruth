import React from "react";

export default function HighlightedText({ html, text = "", as: Tag = "span", className }) {
  if (html && typeof html === "string") {
    return <Tag className={className} dangerouslySetInnerHTML={{ __html: html }} />;
  }
  return <Tag className={className}>{text}</Tag>;
}
