# Local performance · 16 December 2026

A [paired Chrome measurement](qa/measure.cjs) used fresh browser contexts, 1440 × 900, localhost Vite development servers and no throttling. The measurement sampled the login screen 1.2 seconds after the email field became visible, before injecting axe.

| Metric | Checkpoint | Updated |
| --- | ---: | ---: |
| Resource transfer size excluding document | 5,009,644 bytes | 3,158,365 bytes |
| Latest observed largest contentful paint | 396 ms | 208 ms |

Initial transfer fell about 37% in this sample. Deferred page loading shifts work to authenticated navigation. A single pair of local runs does not predict production speed. Measure built assets on office hardware and typical networks, including first visit to analytics, inbox responsiveness, sustained polling, layout shift and interaction latency. INP and CLS were not measured.
