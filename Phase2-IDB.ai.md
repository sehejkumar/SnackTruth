### AI Report

### Summary of AI Interactions
- **Tools used**: ChatGPT, Claude
- **Debugging help**:
  - During this phase, AI was used mainly to help with debugging. This is especially true when we were working on the backend. Flask, failed pipelines, docker, and more often provided error outputs we weren't familar with. AI allowes us to quickly learn, remove the blocker, and continue on with the project.
- **Conceptual clarification**:
  - AI also helped provide clarification on unfamiliar technologies (such as flask, docker, etc). This was a few of ours first time with these technologies, and AI was able to expediate the learning time. It was also used to clear up any remaning questions we had regarding how our tech stacked interacted with other components (such as our backend database, endpoints, etc).
- **Code improvement**:
  - One way AI helped improve our code was when writing test cases. It suggested creating a "Flask test client." We took this adivce and were able to implementing effective and helpful tests.
- **Alternative approaches**:
  - MAYBE Talk about web scarping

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
