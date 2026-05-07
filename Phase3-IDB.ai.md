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
  - AI occasionally proposed different strategies, such as ways to structure certain endpoints or ideas for scraping fallback data. These were considered but adopted only when they fit our project constraints.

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
const youtubeUrl = youtubeVideoId 
    ? `https://www.youtube.com/watch?v=${youtubeVideoId}`
    : `https://www.youtube.com/results?search_query=what+is+${encodeURIComponent(currFood.name)}`;
```

- After
```javascript
const youtubeWatchUrl = youtubeVideoId
    ? `https://www.youtube.com/watch?v=${youtubeVideoId}`
    : `https://www.youtube.com/results?search_query=what+is+${encodeURIComponent(currFood.name)}`;

// Embed URL
const youtubeEmbedUrl = youtubeVideoId
    ? `https://www.youtube.com/embed/${youtubeVideoId}`
    : null;
```

- What I learned (2–3 sentences):
  Before, I was simply using the youtube video given the value in the brands table. Now, I understand that there is a special
  embed link that youtube videos have that I need to use in irder to embed videos in the instance pages. 

### Integrity Statement
"I confirm that the AI was used only as a helper (explainer, debugger, reviewer) and not as a code generator. All code submitted is my own work."
