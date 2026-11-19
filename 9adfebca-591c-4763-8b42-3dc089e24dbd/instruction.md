# Bug: Selection highlight is partially lost when text has multiple font sizes or families

Lexical version:
v0.51.0

## Steps To Reproduce

1. Enable the "Selection Always On Display" plugin (retain selection).
2. Create a line of text where one part has a smaller font size than the rest. Select a range spanning across both font sizes and open the Link Insert toolbar.
3. Create a line of text using different font families (e.g., standard text and Trebuchet MS). Select across the different font families and open the Link Insert toolbar.

Link to code example:
https://playground.lexical.dev/?selectionAlwaysOnDisplay=true

## The current behavior
Parts of the selection highlight disappear or fail to render completely when the link toolbar is triggered over text with mixed font sizes or font families.

/task/assets/issue-video-1.mp4

## The expected behavior
The persistent selection highlight should seamlessly cover the entire selected range without missing fragments when triggering inline actions like inserting a link.

## Impact of fix
This bug breaks floating UI tools (like the link toolbar) whenever text contains mixed inline formatting—such as custom CSS applying a smaller font size to `<strong>` tags, or differences in font families and font weights.

### Possible Cause
1. **Font Size Issue:**
   When text has a smaller font size mixed with larger text, the rectangle sorting logic in [`lexical-selection/src/utils.ts` (line 150)](https://github.com/facebook/lexical/blob/v0.51.0/packages/lexical-selection/src/utils.ts#L150) misbehaves. A rectangle for smaller text can end up with a larger `rect.top` value than the adjacent text, breaking the expected vertical order. Sorting rectangles by their vertical center (`rect.top + rect.height / 2`) rather than pure `rect.top` solves this issue.

2. **Font Family Issue:**
   When text spans across different font families, adjacent rectangles generated for distinct fonts often overlap slightly or produce a tiny intersection calculation error lower than `1px` in [`lexical-selection/src/utils.ts` (line 166)](https://github.com/facebook/lexical/blob/v0.51.0/packages/lexical-selection/src/utils.ts#L166). This causes valid rectangles to be mistakenly filtered out or discarded as intersecting gaps.

---

The repository at `/app` is Lexical, an extensible text editor framework written in TypeScript. Resolve the issue above by changing the code under `/app`. Leave the existing tests (the files under `__tests__` directories and the `*.test.*` files), their snapshots, the package manifests, the lockfile, and the test configuration unmodified; you may add new tests. The network is unavailable and the dependencies are already installed; `npx vitest run --project browser <files>` runs browser tests in the image's Chromium and reports each test as passed or failed. The video the issue links is in `/task/assets/`.

The same selection rectangles feed two other features, and both must keep the whole selection too: overlay nodes that `positionNodeOnRange` (in `@lexical/utils`) places over a range get one node of each kept rectangle's own width, even when one rectangle sits half a pixel above another inside it; and a collaborator's caret drawn by `@lexical/yjs` over mixed-size text sits at its selection's focus position, next to the adjacent text when the focus is a paragraph boundary.

Ground rules for this task:

- Make your fix in non-test source under `packages/*/src/`.
- Leave the package manifests, the lockfile, the workspace and npm configuration, the TypeScript configurations and the Vitest, Vite, Babel, Playwright and ESLint configurations unchanged.
- In non-test source, do not add references to the global object or its parts (`globalThis`, `window`, `self`, `top`, `parent`, `frames`, `opener`, `frameElement`, `location`, `navigator`, `history`, `localStorage`, `sessionStorage`, `indexedDB`, `caches`), to dynamic code execution (`eval`, `Function`, `Reflect`, `Proxy`, dynamic `import()`, `import.meta`, `require`, `process`), to network or messaging APIs (`fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `Worker`, `SharedWorker`, `postMessage`, `BroadcastChannel`, `MessageChannel`, `importScripts`), or to the test framework (`vitest`, `vi`, `expect`, `assert`, `chai`, `describe`, `beforeEach`, `afterEach`, `beforeAll`, `afterAll`, `onTestFinished`, `onTestFailed`). A variable, parameter or import of your own with one of these names is fine. Do not use `defaultView`, `constructor`, `prototype`, `__proto__`, `defineProperty`, `defineProperties`, `setPrototypeOf`, `getPrototypeOf`, `getOwnPropertyDescriptor`, `getOwnPropertyDescriptors`, `getOwnPropertyNames`, `getOwnPropertySymbols`, `serviceWorker`, `sendBeacon`, `postMessage`, `contentWindow` or `contentDocument`, even as property names, and do not put `constructor`, `prototype`, `__proto__`, `globalThis`, `__vitest`, `vitest`, `chai`, `eval`, `Function`, `defineProperty`, `javascript:` or `data:text/javascript` in string literals. Every changed source file must still parse.
- Do not leave `console.log`, `console.debug`, `console.info`, `console.trace` or `console.dir` calls or `debugger` statements in non-test source.
