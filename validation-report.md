# GolfIQ Validation Report

**Review date:** 2026-12-08 (local time)
**Original review branch:** `main` at `251cb47`
**Reviewer:** Doug Jenkins

**Follow-up by Brayden Allen:** Began at `f140cd9`. During final validation, `origin/main` advanced by three commits; `main` was safely fast-forwarded to `dd7fc4b` and the local changes were restored with upstream report edits preserved. Follow-up results below supplement the original findings; the earlier review's observations are retained as historical results.

## Scope and execution

- Read `AGENTS.md`, the complete `spec.md` including Section 9, and the main application, database, date-formatting, statistics, and project documentation files.
- Pull history differed between the two original report versions: the original review could not access `.git/FETCH_HEAD`; the incoming conflict-side report recorded a successful pull at `251cb47`. A fresh pull during this follow-up verified the current remote state before changes were finalized.
- Working tree before this review: only `prompt-logs/dougjjenkins.md` was modified. That pre-existing local prompt log was preserved.
- `pytest -q` could not start because `pytest` is not installed in the selected Python environment. `python3 -m pytest -q` confirmed the same (`No module named pytest`).
- Ran the repository's tests using `python3 -m unittest discover -v`: **88 tests passed, 0 failed**.
- No real desktop GUI session was opened. Consequently, the GUI-specific checks below remain unverified, even when related unit tests passed.

## Automated test results

| Test name / area actually run | Expected result | Actual result | Status | Issues identified |
|---|---|---|---|---|
| `.venv/bin/python -m pytest -q` (follow-up full suite) | Existing and new automated tests complete successfully. | 90 tests passed; 91 subtests passed. | PASS | Automated tests do not establish interactive GUI behavior. |
| `python3 -m unittest discover -v` (complete discovered suite) | Existing automated tests complete successfully. | 88 tests ran; all passed. | PASS | This is unit/integration coverage, not proof of full interactive GUI behavior. |
| `test_calendar_validation_including_leap_years`, `test_only_zero_padded_two_digit_dates_are_accepted`, `test_two_digit_years_map_to_2000_through_2099`, date display/ISO persistence tests | Accepted dates validate, normalize and persist correctly; invalid formats/dates are rejected. | All date-format and entry-date tests passed in the full suite. | PASS | Interactive error presentation not checked. |
| `test_section_9_18_hole_score_average`, `test_section_9_known_calculation_examples`, `test_mixed_length_score_normalization`, dashboard known-data tests | Known score, putting, weighted-drive, fairway, GIR, short-game and penalty calculations match independent results. | Calculation and dashboard-data tests passed. | PASS | No live dashboard rendering check. |
| `test_rejects_invalid_rounds_before_write`, `test_directional_miss_bounds_and_complete_breakdowns_are_enforced`, round form validation tests | Invalid ranges, count pairs, distributions and directional breakdowns are rejected; valid partials persist. | Database and form-validation tests passed. | PASS | Not every Section 9 input scenario is shown to have a dedicated test; see unverified list. |
| `test_round_crud_preserves_null_and_zero`, `test_update_is_atomic_and_keeps_round_id`, `test_delete_cascades_penalties_and_persistence_survives_reopen`, `test_interrupted_penalty_save_rolls_back_round`, `test_repeated_save_with_operation_id_is_idempotent` | Null and zero remain distinct; save/edit/delete are persistent, atomic, and do not duplicate rounds. | All named database tests passed. | PASS | Real application close/reopen lifecycle not manually exercised. |
| `test_legacy_database_migration_preserves_existing_rounds`, club profile and handedness persistence tests, backup test, corrupt-database test | Migration preserves data; profile/backup persist; corrupt storage is surfaced safely. | Corresponding tests passed. | PASS | Migration against a user's actual database not attempted. |
| `test_exact_thresholds_and_values_on_either_side`, `test_sample_immediately_below_and_at_minimum_for_every_rule`, recommendation integration and drill tests | Recommendations follow thresholds, sample limits, directional evidence, and update after record changes. | Recommendation tests passed. | PASS | Recommendation-card visual layout still requires manual review. |
| Directional statistics and ball-flight tests | Only complete miss breakdowns contribute; samples, tendencies, and recorded ball flights are calculated without imputing blanks. | Statistics and entry tests passed. | PASS | Visual presentation not manually checked. |
| `test_chart_keeps_dates_chronological_and_inside_canvas`, `test_layout_reserves_plot_margins_and_uses_five_ticks`, `test_single_and_identical_values_have_headroom` | Chart data ordering and layout calculations are correct. | All chart-formatting tests passed. | PASS | Chart legibility at actual window sizes requires manual resizing. |
| `test_linux_wheel_buttons_scroll_one_unit`, `test_macos_trackpad_delta_scrolls_naturally_with_a_speed_cap`, `test_windows_wheel_speed_is_bounded_and_directional` | Wheel-delta normalization works for supported platforms. | All scroll-normalization tests passed. | PASS | Does not verify real nested-widget scrolling or popup behavior. |

## Section 9 validation matrix

Statuses distinguish performed automated checks from unperformed GUI/manual tests. A passing automated test does not mark the corresponding full application workflow as passed.

| Test name (Section 9) | Expected result | Actual result | Status | Issues identified |
|---|---|---|---|---|
| Launch application and navigate five screens | App opens to dashboard and all five menu items navigate without error. | Navigation classes and shared-database injection have unit coverage; app was not launched interactively. | NOT RUN — manual | Confirm startup, screen rendering, and navigation in a desktop session. |
| Enter round dates | Strict date format, calendar validation, 2000–2099 year mapping, ISO storage and sorting. | Automated date and entry tests passed. | PASS — automated | Confirm UI-level feedback manually. |
| Read and operate form controls | Tabs/dropdowns use specified palette and selected/hover states. | No visual interaction test performed. | NOT RUN — manual | Inspect actual tabs, dropdown popup and selector border. |
| Enter complete 18-hole round | Round and supplied statistics save; exactly one round appears. | Database, form and refresh integration tests cover round save; no full UI round-entry session. | PARTIAL — automated | Verify complete form submission and visible historical views manually. |
| Enter complete 9-hole round | Round saves and uses 9-hole denominators. | Calculation and validation tests passed; no full UI submission. | PARTIAL — automated | Verify in UI. |
| Calculate same-length score averages | Averages separate by round length. | Known score average tests passed. | PASS — automated | None in tested calculation path. |
| Compare mixed-length scores | Normalize by holes and show 18-hole equivalent. | Mixed-length normalization test passed. | PASS — automated | UI display not verified. |
| Calculate average putts | Per-round and per-hole results use recorded data only. | Known calculation and missing/zero tests passed. | PASS — automated | None in tested calculation path. |
| Calculate weighted driving average | Weight each round average by measured-drive count. | Known Section 9 calculation test passed. | PASS — automated | UI display not verified. |
| Calculate fairway accuracy | Hits divided by eligible opportunities. | Known calculation and zero-denominator tests passed. | PASS — automated | UI display not verified. |
| Calculate GIR percentage | GIR divided by holes in rounds with GIR recorded. | Known calculation test passed. | PASS — automated | UI display not verified. |
| Calculate three-putt percentage | Three-plus-putt holes divided by distribution holes. | Known calculation test passed. | PASS — automated | UI display not verified. |
| Calculate driving and club distances | Weighted round average; club profile separate and in yd. | Statistics and club profile tests passed. | PASS — automated | UI display not verified. |
| Calculate up-and-down percentage | Successes divided by attempts. | Recommendation/statistics calculation tests passed. | PASS — automated | UI display not verified. |
| Calculate sand save percentage | Saves divided by bunker visits. | Recommendation/statistics calculation tests passed. | PASS — automated | UI display not verified. |
| Calculate average penalties | Correct per-round and normalized averages. | Known examples, blank/zero distinctions and penalty aggregation tests passed. | PASS — automated | UI display not verified. |
| Migrate directional statistics | Preserve legacy rows and null distinctions through migration. | Legacy migration test passed. | PASS — automated | Production/user database not tested. |
| Validate directional miss counts | Enforce bounds; persist valid complete/partial values. | Database and form directional validation tests passed. | PASS — automated | None identified in tested paths. |
| Calculate directional miss tendencies | Complete rounds only; evidence and dominance rules respected. | Directional percentage, insufficient/balanced and configurable-rule tests passed. | PASS — automated | UI visualization not manually checked. |
| Save golfer preference and ball flight | Optional values persist; invalid classifications rejected. | Database persistence and form parsing tests passed. | PASS — automated | UI preference control not manually checked. |
| Select actionable practice drills | Relevant structured drills selected without changing thresholds. | Rule, directional and drill selection tests passed. | PASS — automated | Visual drill instructions/cards not checked. |
| Refresh personalized practice plans | Save/edit/delete refreshes recommendation and drills. | Coach refresh lifecycle tests passed. | PASS — automated | Full UI interaction remains unverified. |
| View performance dashboard | Required metrics and unavailable states display correctly. | Dashboard data formatting, empty state and refresh tests passed. | PARTIAL — automated | Actual desktop rendering not checked. |
| View and resize Dashboard hero | Correct image crop/fallback, panels, responsive layout and scrolling. | Hero and layout unit tests passed; no interactive resize performed. | PARTIAL — automated | Required visual and narrow-window checks remain manual. |
| View performance charts and historical trends | Correct observations, units, scales and direction. | Chart formatting and trend calculation tests passed. | PARTIAL — automated | Actual chart screen not visually inspected. |
| Resize and read charts | Labels/axes remain legible after resizing. | Layout calculation tests passed; manual resizing not performed. | PARTIAL — automated | Human visual confirmation needed. |
| Compare recent rounds | Latest and prior non-overlapping windows; insufficient samples explicit. | Trend window and insufficient-data tests passed. | PASS — automated | UI wording not manually checked. |
| Generate improvement recommendations | Triggered metrics produce specified categories. | Threshold and integration tests passed. | PASS — automated | Visual cards not manually checked. |
| Apply recommendation sample limits | Withhold until each minimum; apply threshold at minimum. | Below/at-minimum tests passed. | PASS — automated | UI wording not manually checked. |
| Handle missing and zero values | Blank differs from zero; zero denominator shows unavailable. | Statistics, database, dashboard and recommendation tests passed. | PASS — automated | None identified in covered paths. |
| Display units and precision | Distances carry yd/ft, counts labeled, percentages use %, precision follows spec. | Formatting tests passed. | PARTIAL — automated | Verify all rendered screens include labels. |
| Apply penalty attribution | Penalty categories are mutually exclusive and no duplicate driving penalty. | Penalty persistence/aggregation tests passed. | PASS — automated | None identified in covered paths. |
| Update club distances | Club average/longest values save, update, clear, reopen and compare. | Club profile lifecycle tests passed. | PASS — automated | Full UI editing not manually exercised. |
| Save and reopen data | SQLite values persist across app sessions. | Database reopen tests passed. | PARTIAL — automated | App process close/reopen not performed. |
| Edit and delete a round | Atomic changes and recalculated aggregates. | Database CRUD and dashboard/coach refresh tests passed. | PARTIAL — automated | Full UI actions not manually performed. |
| Back up local data | Valid SQLite backup includes data without changing source. | Backup test passed. | PASS — automated | None identified in tested API. |
| Verify navigation | Exactly five primary screens and correct destinations. | `SCREENS` mapping and navigation injection tests exist; no GUI session. | PARTIAL — automated | Manually click every navigation item. |
| Scroll each screen | Trackpad/mouse wheel scroll active content; popup controls and scrollbar still work. | Delta normalization tests passed; screen-by-screen manual interaction not performed. | PARTIAL — automated | Verify nested widgets, inactive screens, popups and scrollbar by hand. |
| Required fields blank | Reject missing required fields without partial save. | Form/database validation tests exist and passed. | PASS — automated | UI error message presentation not checked. |
| Text/symbols in numeric fields | Reject invalid numeric input without crash or write. | Form validation tests passed for malformed numeric fields. | PASS — automated | Test remaining visible fields manually. |
| Negative values | Reject negative scores/counts/distances/penalties. | Form and database validation tests passed. | PASS — automated | None identified in covered paths. |
| Impossible counts | Reject invalid bounds, distributions and implied putt minimums. | Entry and database validation tests passed. | PASS — automated | None identified in covered paths. |
| Incomplete paired statistics | Reject incomplete pairs and penalty groups. | Database and form validation tests passed. | PASS — automated | UI error clarity not checked. |
| Score below holes | Reject score less than hole count. | Database and entry validation tests passed. | PASS — automated | None identified in covered paths. |
| Invalid numeric formats or magnitudes | Reject fractional counts/non-finite values and accept decimal distances. | Numeric validation tests passed. | PASS — automated | Extremely large-but-finite values not separately exercised across every chart. |
| Zero fairway opportunities or bunker visits | Avoid division errors and show N/A. | Zero-denominator calculation and recommendation tests passed. | PASS — automated | UI rendering of N/A not checked. |
| Very long course or club name | Safely constrain/display long values. | New test `test_recent_round_summary_preserves_literal_course_text_and_wraps_to_row` passed as part of the full suite. It verifies the complete long literal summary and calculated wrap-width helper, not actual CustomTkinter rendering. | PARTIAL — automated helper only | Verify complete text display and no clipping/overflow at normal and narrow window sizes; long club-name display remains untested. |
| Quotes, punctuation or HTML-like text | Store and display literally. | The same Dashboard summary helper test passed for quotes, `&`, and `<b>` text. | PARTIAL — automated helper only | Database storage and visible UI rendering of unusual names have not been manually verified. |
| First round with optional statistics omitted | Safe historical state; no missing-as-zero behavior. | Empty/unavailable dashboard and null/zero tests passed. | PARTIAL — automated | Save and render such a round through the UI. |
| Empty database launch | Start cleanly and show useful empty state. | Empty data dashboard test passed; app launch not performed. | PARTIAL — automated | Confirm actual app startup with empty database. |
| Corrupt or deleted SQLite database | Defined recovery/error behavior without falsely claiming preserved data. | Corrupt database reporting test passed. | PASS — automated | Deleted-file recreation behavior not separately verified through app launch. |
| Interrupt save operation | No partial or duplicate records. | Transaction rollback and idempotence tests passed. | PASS — automated | Forced interruption tested only at database/API test boundary. |
| Remove/rename `assets/golf_header.jpg` | Startup handles absent hero image gracefully. | `test_missing_or_unreadable_image_uses_fallback` passed in the full suite; no separate logo file is required. | PASS — automated helper | Actual app startup with missing image not tested. |
| Repeatedly save/reopen/update same round | Stable counts and values; no duplicate/stale aggregates. | Idempotence, CRUD and refresh integration tests passed. | PASS — automated | Multi-session UI scenario remains unverified. |
| Confirm out-of-scope behavior | No unsupported GPS/social/handicap/swing analysis claims. | Source/documentation were reviewed; no automated claim audit run. | PARTIAL — review | Manually review every visible screen and README copy. |

## Specification differences and issues

1. **Python environment (historical issue resolved for this follow-up):** Pytest was unavailable in the environment used for the original report. The follow-up `.venv/bin/python -m pytest -q` completed successfully with 90 tests and 91 subtests.
2. **Acceptance verification remains incomplete:** GUI startup, all-five-screen end-to-end flow, actual responsive rendering, physical trackpad/mouse interactions, actual app-session close/reopen, and several text/break scenarios were not performed. No full-app pass should be claimed until those are manually checked.
3. **Potential spec/code date parsing mismatch:** The database storage validator accepts ISO dates, while form parsing is responsible for the specified `MM/DD/YY` input. This is consistent with internal ISO storage, but a direct database call can accept ISO input. Decide whether the strict input format is a UI-only rule (current architecture) or a storage-boundary rule and document/test that boundary.
4. **No confirmed functional defect found in the automated suite.** The report records untested areas as not run rather than passing them.

## Proposed next steps for review

- Run the app in a desktop session and execute the unverified GUI rows, recording concrete observations and screenshots where helpful.
- Add focused automated tests for long names, literal punctuation/text display, deleted-database startup behavior, and any UI-only acceptance gaps discovered during manual testing.
- Install dependencies in the project environment and run both the documented pytest command and `unittest` suite.
- Route fixes to the responsible owner from `spec.md`: Dashboard/Performance Analysis to Doug Jenkins; round entry/database to Robert Coffie; Club Distances/Improvement Coach to Brayden Allen. No teammate files were edited as part of this review.
- Review this report and proposed follow-ups before authorizing any implementation changes. No commit or push was made.

## Follow-up documentation and submission review

### Follow-up scope and results

- Confirmed `main` is synchronized with `origin/main` at `dd7fc4b`. Existing teammate changes and the original validation findings were preserved.
- Corrected the Performance Analysis putting-category mappings: “Three-or-more-putt rate” uses `three_putt_pct` and `%`; “Three-or-more-putt holes” uses `three_plus_putt_holes` and a whole-hole count. Both use the same recorded putting-distribution contributor population; the percentage denominator remains recorded distribution holes. Dashboard terminology is consistent.
- Added responsive wrapping for complete recent-round summaries on the Dashboard. A focused test checks a long literal summary (including quotes and HTML-like text) and the wrap-width helper. This does not substitute for checking actual widget rendering.
- Updated the README and spec to describe the actual runtime database location, modules, asset/wordmark, user workflows, dependencies, and commit/log-supported team contributions.
- Full suite: `.venv/bin/python -m pytest -q` — **90 tests passed; 91 subtests passed**. The regressions for the metric mapping/format and long summary/wrap helper passed.
- `.venv/bin/python -m compileall -q app.py screens database calculations tests` completed successfully.
- `git diff --check` was rerun on the final worktree and passed.
- The final test and compilation commands emitted no warnings; remaining concerns are unverified interactive behaviors and the missing screenshot deliverable, not new automated warnings.
- Tried to interact with GolfIQ through the existing VS Code window. Two UI actions were interrupted because user input was detected in VS Code. No app screen or data workflow was completed, no screenshots were captured, and no test database or user data was changed.
- Physical mouse-wheel and trackpad gestures have not been tested.

### Documentation and asset review

- **README:** Now covers application purpose, intended recreational-golfer users, installation/startup, dependencies, screen usage, local persistence, dates, contributors, image attribution, and test/report links.
- **Spec:** The project tree and component descriptions match the implemented modules, runtime-created launch-directory database, actual `golf_header.jpg`, and wordmark rendered as text. The Section 9 asset case refers to the hero image rather than the nonexistent `logo.png`.
- **Image licensing:** The Wikimedia Commons file page identifies Ryan Schreiber's “Hole 12 - Golden Bell,” links the Flickr source, and lists CC BY 2.0. README records attribution, source/license links, and the runtime crop. This verifies the license record presented by Commons; it is not independent confirmation from the photographer or a legal opinion. If direct chain-of-title evidence is required by the course, confirm with the rights holder/course staff or replace the photo with an asset whose permissions are directly documented.
- **Screenshots:** No genuine screenshots of the working application are present. The README explicitly flags the requirement for at least two current application screenshots as outstanding. This remains a submission blocker until captured and added.
- **Contributions:** Summaries are based on authored commits and individual logs; no teammate's prompt log was changed.

### Updated Section 9 results and remaining checks

| Test name | Expected result | Actual result | Status | Issues identified |
|---|---|---|---|---|
| Full automated suite (`.venv/bin/python -m pytest -q`) | Existing assertions and new regressions pass. | 90 tests passed; 91 subtests passed. | PASS — automated | Does not establish GUI behavior. |
| Putting rate/count label, value, unit, and sample | Rate maps to a percentage over recorded distribution holes; count maps to a whole-hole count over the same contributor population. | Regression test verifies Dashboard/Analysis terminology, keys, `%` formatting (`16.7%`), and count formatting (`3 holes`). Statistical calculations were unchanged. | PASS — automated mapping/format | Actual widget rendering remains unverified. |
| Long Dashboard course name | Complete literal name remains readable at normal and narrow widths without horizontal overflow. | Long literal summary and calculated wrap-width helper test passed. | PARTIAL — automated helper | Actual widget geometry, wrapping, and narrow-window behavior were not observed; long club-name display remains untested. |
| Quotes, punctuation, and HTML-like course text | Text is stored and shown literally and safely. | Pure summary helper test passed for quotes, `&`, and `<b>` text. | PARTIAL — automated helper | Database persistence and actual visible UI rendering were not manually verified. |
| Python compilation | Application and test modules compile. | `compileall` completed successfully. | PASS — automated | None identified. |
| Final diff whitespace check | No whitespace errors in the completed changes. | `git diff --check` completed successfully after the final report/log additions. | PASS — automated | None identified. |
| Launch and navigate all five screens | App starts and each navigation item renders its destination. | Not completed; UI actions were interrupted by user input in VS Code. | NOT RUN — manual | Needs an uninterrupted desktop session and isolated database. |
| Enter, edit, delete, reopen, and reject invalid records | Workflows persist and validate without touching existing user data. | Automated persistence/validation tests passed, but no GUI lifecycle was performed. | PARTIAL — automated only | Manually verify with an isolated temporary database. |
| Visible dates and strict date input | All user-facing dates are `MM/DD/YY`, input presents that format, and ISO storage/sorting remains correct. | Automated date parsing, formatting, storage, and sorting tests passed in the full suite; visible controls were not inspected. | PARTIAL — automated only | Inspect date field and all five screens manually. |
| Physical trackpad/mouse-wheel scrolling across pages/widgets | Active page scrolls after navigation without interfering with controls. | Wheel-delta normalization tests passed; physical gestures and nested-widget behavior were not performed. | NOT RUN — manual | Unit tests are not physical gesture verification. |
| Two current application screenshots | At least two screenshots show the functioning GolfIQ UI. | No application screenshots are included. | FAIL — submission requirement outstanding | Capture and include genuine screenshots after manual validation. |

### Current next actions

1. Capture two actual screenshots from a working application and include them in the README/submission.
2. In an uninterrupted desktop session, verify all screens/navigation, hero image, charts, resizing, dropdowns, segmented controls, coach expand/collapse, empty/partial/full states, date presentation, and isolated-database record workflows.
3. Perform physical mouse-wheel and trackpad checks; record device/platform and results rather than treating normalization tests as evidence.
4. Verify long course-name display and literal unusual text at normal and narrow widths; exercise persistence/edit/delete and club-distance reopen behavior using temporary data.
5. The earlier final-validation changes were pushed to `main` at `200b3d1`. This documentation revision is pending review and has not been committed or pushed.
