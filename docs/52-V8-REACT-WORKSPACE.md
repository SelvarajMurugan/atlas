# V8 · Integrated stakeholder workspace

Open http://127.0.0.1:8766/workspace. The React route runs on the same local service as Repository Intelligence, Settings and the preserved Sign In explorer. From the simulated installation, use the workspace link to retain the selected repository scope. In the TLS reader, the same component runs with a restricted organization selector inherited from Repository Intelligence. No public inventory is treated as source evidence.

## Demonstration

1. Open the customer-web three-hop candidate and step through the Orders, Fulfilment and Billing links. Try the reverse dependency direction from Billing. Use Repository Intelligence for file evidence and the full entity graph.
2. Choose a sample success, error or asynchronous scenario. Play, pause, move in either direction, reset and change speed. Reduced motion disables autoplay and retains manual stepping. The current phase is written out and exposed to assistive technology. The active arrow represents the current hop. A handoff without two known endpoints appears as a text step.
3. Search for invoice and request an explanation in English and Korean. Choose a cited item to inspect the source location. Sample data uses deterministic explanations. A corporate-model result carries an unverified label.
4. Switch perspectives. Developers see symbols and APIs, leads see coverage exceptions and test signals, architects see events and resources, product owners see journeys and UI routes, program managers see indexed versus exceptional repositories, QA sees tests and illustrative scenarios, and directors see portfolio coverage and language count. These are evidence counts. Team ownership, business KPIs, actual test pass rates and release risk require independent data.
5. Disconnect the sample installation and verify its workspace empties. A failed refresh removes the current view. A changed graph version remounts the workspace to clear explanations, selections and traces.

## Build and verification

The React source is frontend/src/workspace.tsx. Run npm ci if an approved lockfile is supplied or install the dependencies from the approved registry, then npm run workspace in frontend. This performs TypeScript validation and bundles v5/workspace.js. The local server combines the bundle with v5/workspace.html and v5/workspace.css. The existing npm run build produces the separate enterprise frontend. Its legacy service does not automatically inherit this route.

Set NODE_PATH to a test installation of jsdom 26.1.0, start the sample server and run node tests/workspace-ui.cjs and node tests/v53-ui.cjs from the source root. These execute the served pages in an isolated DOM. Verify font rendering, arrow motion, keyboard focus, screen reader behavior and 390/768/1440 pixel layouts in supported browsers before visual acceptance. Large inventory selectors are not virtualized. The backend benchmark cannot establish browser performance.
