# Phase 4 test evidence: campaign approval and session revocation

All results are from automated tests against **SQLite** (the PostgreSQL run is in `PHASE4_REPORT.md`). Everything is **simulated verification**: mock providers, synthetic data, no real recipient.

## Bulk-message approval (maker-checker)

Code: `backend/app/services/approvals.py`, `backend/app/api/routes/campaigns.py`, `newsletter_studio.py::save_design`, `outbound.py::_start`, `workflows.py`. Tests: `backend/tests/test_campaign_approval.py` (17 tests, 24 cases with parametrisation) and `test_security_matrix.py::test_sec01_the_author_of_a_campaign_cannot_approve_it_alone`.

| Requirement | Test |
|---|---|
| Full flow Draft, Submitted, Reviewed, Approved, Scheduled; every person and step recorded (campaign, newsletter, broadcast) | `test_full_flow_records_every_person_and_step` |
| Creator cannot review, approve or reject | `test_the_creator_cannot_review_approve_or_reject` |
| Someone who edited the draft cannot approve it | `test_someone_who_edited_the_draft_can_never_approve_it` |
| Cannot skip steps or schedule without approval, by direct API | `test_cannot_skip_steps_or_schedule_without_approval_by_direct_api` |
| Unauthorised roles refused | `test_only_approver_roles_may_review_or_approve` |
| Editing audience, content, channel or variables cancels every approval | `test_editing_after_submission_clears_every_approval` (6 cases) |
| Editing a scheduled item unschedules it; an unchanged save keeps the approval | `test_editing_a_scheduled_item_unschedules_it`, `test_an_unchanged_save_keeps_the_approval` |
| Rejection needs a comment, returns to the writer, can be resubmitted | `test_rejection_needs_a_comment_and_returns_it_to_the_writer` |
| The worker refuses an item changed behind the API or approved by its own author | `test_the_worker_refuses_anything_without_a_current_valid_approval` |
| Approver roles configurable by a Super Administrator only | `test_approver_roles_are_configurable_by_a_super_administrator_only` |
| A broadcast needs a usable (Meta-approved, unflagged) template at every step | `test_a_broadcast_needs_a_usable_template_at_every_step` |
| Workflows that message patients need an independent publisher | `test_a_workflow_that_messages_patients_needs_an_independent_publisher`, `test_workflow_rule_unit` |
| Routine reminders are outside the per-message approval | `test_automatic_reminders_do_not_need_per_message_approval` |

Not covered by an automated test: the browser flow of the approval panel (type-checked only; the two-person e2e scripts `flows.mjs` and `outbound.mjs` were updated and run in the final regression).

Residual risks: workflow publication only excludes the creator and the last editor; broadcasts with template variables do not pass the variables to Meta yet (they are refused by Meta when live sending is switched on; live sending is off).

## Session revocation

Code: `backend/app/services/sessions.py`, `api/deps.py`, `routes/auth_users.py`, migration `0022_sessions`. Tests: `backend/tests/test_sessions.py` (19 tests).

| Requirement | Test |
|---|---|
| Logout revokes the session and its refresh token | `test_logout_revokes_the_session_and_its_refresh_token` |
| Logout everywhere affects only that person | `test_logout_all_ends_every_device_of_the_person_only` |
| Active session list; end one of mine only | `test_my_sessions_list_marks_this_device_and_ends_one_of_mine_only` |
| Administrator can see and force sign-out | `test_an_administrator_can_see_and_force_sign_out` |
| Deactivation, password reset, role change end sessions | `test_deactivation_password_reset_and_role_change_end_sessions`, `test_changing_the_permissions_of_a_role_…` |
| Password change keeps only a fresh session | `test_password_change_ends_all_other_sessions_and_issues_a_working_one` |
| Two-step sign-in change ends other devices | `test_enabling_two_step_sign_in_…` |
| Short access tokens; renewal | `test_an_expired_access_token_is_refused_but_the_session_can_renew_it` |
| Inactivity and absolute limits; configurable | `test_idle_and_absolute_limits_end_a_session`, `test_the_hospital_can_set_the_lifetimes_…` |
| Refresh rotation; reuse revokes; two tabs are not theft; atomic swap | `test_refresh_token_rotates_…`, `test_two_tabs_refreshing_together_…` |
| WebSocket: single-use short ticket; revoked session closes the socket | `test_a_websocket_ticket_…`, `test_a_revoked_session_cannot_use_a_ticket_…` |
| Several workers agree (state in the database) | `test_two_database_sessions_agree_about_a_revocation`, `test_lockout_is_stored_in_the_database_…` |

Not verified: behaviour with several real backend processes and with PostgreSQL under load (state is in the database by design; the PostgreSQL suite run is reported separately); the browser sign-in renewal path (type-checked, covered by the e2e login scripts).

Known limits: there is no screen to edit role permissions (revocation on a role change fires at start-up and through the code path tested above); behind a reverse proxy the per-address limit needs uvicorn to trust the proxy headers (`FORWARDED_ALLOW_IPS`, set in `docker-compose.prod.yml`).
