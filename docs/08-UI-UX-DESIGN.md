# 08 | UI/UX design
## Experience principles
Business functionality first, technical detail on demand. Deep navy enterprise design, high contrast, restrained blue accents, teal data nodes and amber messaging nodes. Status labels are text as well as colour. Motion illustrates call direction, not actual timing unless showing runtime evidence. Accessible reduced-motion and keyboard controls.

## Screens and hierarchy
Overview: counts from actual scan, snapshot freshness, scope and coverage warning. Journeys: search/select Sign In variant. Explorer: sequence of source-derived calls, return arrows, current execution cursor, play/pause/next, progress, separate async view. Inspector: type, exact symbol, repo/path/line/hash, code excerpt and evidence state. Architecture: graph projection and links. Data/events: DB tables and Kafka topics/consumers. Runtime: synthetic/observed banner, waterfall spans, mismatch notes. Search: matching symbols/services with navigation. Change intelligence: scan delta, additions/removals. Target admin: queue, access, review and governance.

## POC layout
Desktop: header with title and scan state, KPI strip, left journey/scenario and playback, central graph/sequence, right evidence inspector. Lower runtime view, source search and delta. Responsive stacking for small screens. Offline file provides read-only visualization. Local server provides rescan. Provide full-screen presentation via browser and reduced motion. Source snippets rendered as escaped text, not HTML; no arbitrary links generated from repository data.

## Interaction rules
Selecting a step highlights corresponding node/edge; return steps explicitly labelled derived; async events show distinct semantics. Play uses a fixed demonstration interval (not measured latency). Clicking a component shows exact evidence. Graph generated from snapshot, not hardcoded service list. Warnings distinguish source-resolved, inferred, unresolved, synthetic observation. Search matches only available graph data; target server enforces ACL.

## Acceptance
Usable at 1366x768 and mobile width, keyboard-operable native controls, reduced motion support, no overlap in compact layout, no misleading live production indicators, no invented counts, every displayed source node traceable to fixture file. Browser test needed on corporate supported browser; POC smoke tests validate data and HTML generation, not full accessibility certification.
