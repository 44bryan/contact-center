# Design system: MICEI Contact Centre

Updated 21 December 2026 for the approved redesign. The tokens and styles are in `frontend/src/index.css`, and the components in `frontend/src/components/`. Pages use these and do not define their own colours.

## Principles

- **Colour has one meaning.** Teal is staff and main actions. Blue is the AI assistant. Amber is waiting. Red is urgent or destructive.
- **Never colour alone.** Every status has an icon or a word.
- **Nothing is invented.** If the server does not give a figure, the page does not show it. Simulated parts say so.
- **Plain words.** Short labels in English and French. No record IDs in forms.

## Main tokens

| Token | Light | Dark | Use |
|---|---|---|---|
| `--ground`, `--surface`, `--sunken` | `#F1F5F9`, `#FFFFFF`, `#F8FAFC` | `#0B1A2B`, `#12263A`, `#0E2032` | Page, panel, inset area |
| `--rail` | `#102A43` | `#081421` | Side menu |
| `--ink`, `--ink-2`, `--ink-3` | `#0F172A`, `#475569`, `#526173` | `#E8EEF5`, `#B6C4D3`, `#92A5BA` | Text, secondary text, hints |
| `--line`, `--control` | `#DCE4EC`, `#7F8EA3` | `#22394F`, `#627A94` | Dividers, borders of controls |
| `--staff` | `#0F766E` | `#1FA394` | Main actions, staff |
| `--ai` | `#2563EB` | `#5B8DF5` | AI assistant |
| `--wait`, `--urgent` | `#C97A12`, `#C2352B` | In `index.css` | Waiting, urgent |
| `--h1` to `--h5` | Navy scale | Navy scale | Charts of quantity |
| `--c-ai`, `--c-staff`, `--c-wait` | In `index.css` | In `index.css` | Chart parts: who handled the conversation |

Each colour with text has a `-soft` background and an `-ink` text version that pass WCAG AA together.

Corners: 6px controls, 10px panels, 12px dialogs. Side menu 232px, top bar 60px. Buttons and fields are 36px high, and 44px on phones.

## Type

Atkinson Hyperlegible Next, kept in the project, so no outside request is made. It is designed to keep similar characters apart. Numbers use tabular figures.

## Components

| Component | File | Notes |
|---|---|---|
| `Button`, `IconButton`, `LinkButton` | `ui.tsx` | `primary`, `danger`, `quiet`. `busy` prevents a second click |
| `Panel`, `QueryState` | `ui.tsx` | One loading, error, no-access and empty state for every page |
| `Table` | `ui.tsx` | Sort, filter, pages. Becomes cards on phones |
| `Kpis`, `Change` | `ui.tsx` | Figures, with the change from the period before |
| `FormDrawer`, `Form`, `Field` | `ui.tsx` | Checks each field, shows the reason beside it, protects unsaved text |
| `Picker`, `ContactPicker`, `ConversationPicker` | `ui.tsx`, `records.tsx` | Search by name or phone in place of an ID |
| `ask`, `toast` | `ui.tsx` | Confirmation and result messages |
| `Columns`, `Bars`, `Donut`, `SegBar` | `charts.tsx` | Recharts. Units, tooltips and a table view |

## Charts

- One axis. No 3D. Bars start at zero.
- Quantity uses the navy scale. Meaning colours are used only for AI, staff and waiting.
- Values are printed beside bars and in legends, so colour is never needed.
- The current day is lighter, because it is not finished.

## Text and languages

`t("English text")` finds the French in `frontend/src/lib/fr.ts`, one `English|French` line for each text. In development, `window.__missing` lists text without a translation.
