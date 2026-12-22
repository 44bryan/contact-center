# Dependency audit

Date: 2026-12-22. Nothing was installed or upgraded for this audit.

## Frontend (npm)

Commands run in `frontend/`:

| Command | Result |
|---|---|
| `npm audit --omit=dev` | `found 0 vulnerabilities` |
| `npm audit` | `found 0 vulnerabilities` |

Current direct versions in `package.json`: `vite ^6.4.6`, `react-router-dom ^7.18.8`, `react ^18.3.1`, `typescript ^5.6.2`.
`package-lock.json` is present, so installs are repeatable.

### Before and after the Vite and React Router upgrade

| Package | Before | Problem reported by `npm audit` | After |
|---|---|---|---|
| vite | 5.4.x (up to 6.4.5 affected) | Critical: dev-server path traversal and `launch-editor` issue | 6.4.6 |
| esbuild (through vite) | older 0.2x | Moderate, dev-server only | Updated with Vite 6 |
| react-router-dom | 6.30 (affected range 6.0.0 to below 7.18.3) | High: open redirects, server-side rendering issues, a regular-expression slowdown (ReDoS) | 7.18.8 |

Production exposure before the upgrade was low: the Vite problems only exist while the development server runs
(`npm run dev`), and the production build is plain static files. The app does not use server-side rendering, so
the React Router rendering issues did not apply. The upgrade still removes the findings and the open-redirect
risk in the router itself.

### Compatibility checks done for the upgrade

- TypeScript: `tsc` clean.
- Production build: succeeds.
- Browser regression run: passed.

(These were reported by the earlier upgrade work and were not repeated in this review.)

## Backend (pip)

`pip-audit` is **not installed** in the backend environment (`No module named pip_audit`) and was not installed
for this audit, so there is no vulnerability database result for Python. What was done instead:

- `pip list --outdated` in `backend/.venv` shows only minor or patch updates: fastapi 0.168.1 (0.168.4 available),
  starlette 1.10.0 (1.11.2), python-multipart 0.0.34 (0.0.37), pypdf 7.4.0 (7.4.2), uvicorn 0.57.0 (0.58.0),
  SQLAlchemy 2.0.59 (2.1.10 is a major step, held back by `<2.1`), openai 2.54.0 (3.x), xlsxwriter, pip.
- Pinned versions: **none**. `requirements.txt` uses ranges only (for example `fastapi>=0.115,<1.0`,
  `PyJWT>=2.8`, `cryptography>=42`, `pypdf>=4.2`, `python-multipart>=0.0.9`) and there is no lock file.
  The `>=` floors allow old releases that had known problems, for example python-multipart below 0.0.18
  (denial of service in multipart parsing), pypdf below about 4.3 (parser loops), cryptography below 42.0.4.
  The installed versions are well above those floors, but a fresh install could pick anything inside the range.
- Installed core versions: fastapi 0.168.1, starlette 1.10.0, SQLAlchemy 2.0.59, pydantic 2.14.4, PyJWT 2.15.1,
  python-multipart 0.0.34, cryptography 51.0.1, pypdf 7.4.0, python-docx 1.2.0, openpyxl 3.1.5, python-pptx 1.0.2,
  reportlab 5.1.3, httpx 0.29.0, uvicorn 0.57.0, alembic 1.20.1, psycopg 3.3.10, numpy 2.5.5.
- The file extractors (pypdf, python-docx, openpyxl, python-pptx) parse files from outside. Keep them current.

### Recommended

1. Generate a lock file (`pip freeze` or `pip-compile`) after approval and install from it in production.
2. Raise the floors in `requirements.txt` to the versions now in use.
3. Install `pip-audit` in the build pipeline (not on the server) and run it with `npm audit` on every release.
4. Remove `pytest` from the runtime requirements so the production image does not carry test tooling.
