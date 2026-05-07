import React from "react";
import HighlightedText from "./HighlightedText";

const MemberCard = ({ name, role, imgSrc, bio, responsibilities, commits, issues, tests, name_html }) => {
  return (
    <div className="cursor-default bg-white rounded-lg shadow-md overflow-hidden transition-transform transform hover:-translate-y-1 hover:shadow-xl p-6 flex flex-col items-center">
      <img
        src={imgSrc}
        alt={name}
        className="w-32 h-32 object-cover rounded-full mb-4"
      />
      <h3 className="text-lg font-bold text-gray-800 mb-1">
        <HighlightedText html={name_html} text={name} />
      </h3>
      <p className="text-gray-600 text-sm mb-3">{role}</p>
      {bio && <p className="text-gray-700 text-sm text-center mb-3">{bio}</p>}
      {responsibilities && (
        <p className="text-xs text-gray-600 text-center mb-4">
          <strong>Responsibilities:</strong> {responsibilities}
        </p>
      )}
      <div className="text-xs text-gray-600 space-y-1 text-center">
        <p><strong>Commits:</strong> {commits}</p>
        <p><strong>Issues:</strong> {issues}</p>
        <p><strong>Unit Tests:</strong> {tests}</p>
      </div>
    </div>
  );
};

export default MemberCard;
