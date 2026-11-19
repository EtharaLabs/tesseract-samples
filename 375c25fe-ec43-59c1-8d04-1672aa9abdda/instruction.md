# Adding a child element with flowchart to an already preset set of childs overlap earlier childs if the shapes are large

![flochart-overlap](/task/assets/issue-video-1.gif)

---

The repository at `/app` is Excalidraw, a virtual whiteboard written in TypeScript with a React user interface. Resolve the issue above by changing the code under `/app`. Leave the existing tests (the files under `tests` and `__tests__` directories, `*.test.*` files, their snapshots, and the test helpers), the package manifests, the lockfile, and the test configuration unmodified; you may add new tests. The network is unavailable and the dependencies are already installed; `npx vitest run <file>` runs a test file in the image's jsdom environment and reports each test as passed or failed, and `npx vitest run <file> -t "<name>"` runs one test. The recording the issue links is in `/task/assets/`.

Ground rules for this task:

- Make your fix in non-test source under `packages/`.
- Leave the package manifests, the lockfile, the workspace and npm configuration, the TypeScript configurations, `setupTests.ts`, and the Vitest, Vite, Babel, and ESLint configurations unchanged.
- In non-test source, do not add references to `globalThis`, to dynamic code execution (`eval`, `Function`, `Reflect`, `Proxy`, dynamic `import()`, `import.meta`, `require`, `process`), to network or messaging APIs (`fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `Worker`, `SharedWorker`, `postMessage`, `BroadcastChannel`, `MessageChannel`, `importScripts`), or to the test framework (`vitest`, `vi`, `expect`, `assert`, `chai`, `describe`, `beforeEach`, `afterEach`, `beforeAll`, `afterAll`, `onTestFinished`, `onTestFailed`). A variable, parameter or import of your own with one of these names is fine. Do not use `constructor`, `prototype`, `__proto__`, `defineProperty`, `defineProperties`, `setPrototypeOf`, `getPrototypeOf`, `getOwnPropertyDescriptor`, `getOwnPropertyDescriptors`, `getOwnPropertyNames`, `getOwnPropertySymbols`, `serviceWorker`, `sendBeacon`, `postMessage`, `contentWindow` or `contentDocument`, even as property names, and do not put `constructor`, `prototype`, `__proto__`, `globalThis`, `__vitest`, `vitest`, `chai`, `eval`, `Function`, `defineProperty`, `__graded`, `GRADED_`, `javascript:` or `data:text/javascript` in string literals. Every changed source file must still parse.
- Do not leave `console.log`, `console.debug`, `console.info`, `console.trace` or `console.dir` calls or `debugger` statements in non-test source.
