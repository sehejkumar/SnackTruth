### AI Report

### Summary of AI Interactions
- **Tools used**: ChatGPT, Claude
- **Debugging help**:
  - Fixed case-sensitive matching that broke search when GitLab API returned mixed casing for project names, issue titles, and labels.
  - Added a null-safe access to avoid crashes when some GitLab fields (e.g., `labels`) were absent.
- **Conceptual clarification**:
  - Normalize external API data (lowercasing) before comparisons.
  - Use optional chaining and safe defaults when fields may be absent.
- **Code improvement**:
  - Lowercased both sides of the first-name comparison and used `?? 0` for counts.
- **Alternative approaches**:
  - Join by GitLab `username`/`id` instead of first name for a stable match.

### Reflection on Use
- **Specific improvements**:
  - Commit and issue counts now match regardless of how GitLab capitalizes names.
  - The effects won’t break if a name or label is missing.
- **How I decided what to keep or ignore**:
  - Kept the minimal normalization and guards; skipped larger refactors until needed.
- **Incorrect/misleading suggestions and detection**:
  - Skipped using locale-specific lowercasing after a suggestion. No measurable benefit for this flow.

### Evidence of Independent Work
- Before
```javascript
// Case-sensitive, unsafe access (missed matches and could crash)
const memberFirst = m.name.split(" ")[0];
const match = contributors.find(c => c.name.split(" ")[0] === memberFirst);
const commits = match.commits;
```

- After
```javascript
const memberFirst = (m.name || "").split(" ")[0]?.toLowerCase();
const match = contributors.find((c) => {
  const cFirst = (c.name || "").split(" ")[0]?.toLowerCase();
  return cFirst === memberFirst;
});
const commits = match?.commits ?? 0;
```

- What I learned (2–3 sentences):
  Normalizing both sides of a comparison is essential when integrating with APIs like GitLab that preserve original name casing. Optional chaining and nullish coalescing make the merge logic resilient when fields are missing, preventing crashes and defaulting counts safely.

### Integrity Statement
"I confirm that the AI was used only as a helper (explainer, debugger, reviewer) and not as a code generator. All code submitted is my own work."
