# Integration notes (before the reconstruction)

Question: "24 modified files earlier, 1 now: were changes lost?" **No.**

| Commit | Author | Date (2026-12) | What |
|---|---|---|---|
| `025fe32` | MICEI development (this assistant) | 24, 11:12 | last responsive-redesign commit, merged into `audit/independent-rc` and pushed |
| `d41e270` | 44bryan | 24, 11:33 | "Latest updates": committed exactly the 24 backend/frontend files that had been uncommitted (approval integrity, pilot controls, workflow fixes; migration `0026`; `test_release_controls.py`; `pilot_probe.py`) |
| `7193c14`, `aadc30e`, `769414a` | 44bryan | 24, 11:34-11:46 | on `main`: merge of `audit/independent-rc`, "Fix Render deploy: use main branch, guard SPA fallback", AI SDKs added to requirements. `origin/main` = `769414a` |
| `c8db034` | Codex | 28, 07:09 | tests only: production simulator guards, browser tests wait for observable results |
| `2843d6e` | Codex | 28, 07:14 | `docs/RELEASE_BLOCKER_CLOSURE.md` (release-blocker evidence and pilot gates) |

- `feature/ui-reconstruction` was created from `2843d6e`, so it **already contains all three newer commits**; nothing needs merging. (An earlier message of mine said otherwise: that was wrong.)
- Local `audit/independent-rc` is 3 commits ahead of `origin/audit/independent-rc` (`025fe32`). Nothing of this was pushed by this assistant.
- Render now deploys from `main` (commit `aadc30e`), which explains why the push to `audit/independent-rc` alone did not change the live site; `main` now contains the responsive changes via `7193c14`.
- Side effect to know about: `d41e270` also committed about 31 MB of local audit screenshots (`frontend/e2e/audit-before/*.png`) into the repository. They are in history on `main` too. Removing them from history would need a rewrite and is not done; the files can be deleted from the tree in a normal commit.
- Security controls, approvals, permissions and pilot guards live in the backend and in `frontend/src` components (`approval.tsx`, pilot banner). The redesign must keep them; the backend regression suite and the 29 browser scripts are the guard and are re-run at each checkpoint.
