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

## Improvement Coach video-link follow-up

- Added optional video metadata to the existing drill data model. Only four drill cards currently have curated links; the other drills keep their existing instructions and show no video button because no suitable direct link was verified for them in this pass.
- Checked the public YouTube oEmbed metadata for each included URL on 2026-12-08 and cross-checked the video title/channel and drill relevance in search results. The video pages are not embedded or opened automatically; actual playback from the desktop UI remains unverified.
- Automated coverage checks metadata completeness across all 17 existing drill definitions, direct HTTPS YouTube watch URL validation, optional button visibility, mocked browser invocation, and user-visible browser-launch failure handling.

| Test name | Expected result | Actual result | Status | Issues identified |
|---|---|---|---|---|
| `test_only_complete_verified_video_metadata_is_exposed` | All four included videos have complete metadata and supported URLs; other drills have no partial metadata. | Passed as part of the full suite. | PASS — automated | Video availability may change after the metadata check. |
| `test_video_button_is_opt_in_and_opens_the_curated_url` | A curated drill shows an opt-in button that opens its URL; a drill without a verified link has no video button. | Passed with widget and browser behavior mocked. | PASS — automated | Does not confirm visual appearance or actual playback. |
| `test_invalid_urls_and_browser_failures_are_reported` | Unsupported URLs never reach the browser; unavailable browser errors are shown to the user. | Passed with mocked browser calls and message dialog. | PASS — automated | Does not test an installed browser or network connection. |
| Recommendation selection and thresholds | Video metadata does not change recommendation categories, thresholds, or selected drill order. | `python3 -m unittest discover -s tests -v`: 93 tests ran; all passed, including existing recommendation-selection and threshold assertions. | PASS — automated | No manual Coach interaction was performed. |
| Python compilation and diff whitespace | Changed Python files compile and the patch has no whitespace errors. | `python3 -m compileall -q .` and `git diff --check` completed successfully. | PASS — automated | `pytest` is not installed in the selected Python environment; the repository's unittest suite ran successfully. |

Manual status: No desktop session was launched for this follow-up. Coach-card appearance, clicking the button in the live app, actual browser launch, internet availability, and video playback remain NOT VERIFIED. No test opened an external URL.

## Full practice-drill video coverage follow-up

This follow-up supersedes the earlier four-video coverage snapshot above; that historical result is retained rather than erased. The complete library in `calculations/drills.py` contains 17 drills. Each now has a direct YouTube watch URL, title, instructor/organization, metadata-check date, and a match type distinguishing exact drill demonstrations from related instruction. The Coach card renders a **Watch Practice Video** button for every library item; videos are opened only after user action.

Public YouTube metadata/title and relevance were checked on 2026-12-08. This is not proof of current player availability or subscription-free access. The integrated browser could not play the video stream (codec and Googlevideo 403/aborted errors), so live playback and no-paid-subscription access remain unverified for all 17. No automated test opened an external URL.

| Practice drill | Recommendation category | Video title | Instructor or organization | Video URL | Verification status |
|---|---|---|---|---|---|
| Three-Lane Tee Gate | Driving | Titleist Tips \| Driver Fairway Finder | Titleist | https://www.youtube.com/watch?v=0MzGzW29Dhg | Metadata/relevance checked; playback and free access unverified; related instruction |
| Alignment Stick Start Line | Driving; penalties | Improve Your Aim with these Alignment Stick Drills \| Titleist Tips | Titleist | https://www.youtube.com/watch?v=Q8Y44h_MKx0 | Metadata/relevance checked; playback and free access unverified; related instruction |
| Clubface Start-Line Gate | Driving | FIX YOUR SLICE (FOREVER)- START WITH THE CLUBFACE | Rick Shiels Golf | https://www.youtube.com/watch?v=k_t6NJHEqXM | Metadata/relevance checked; playback and free access unverified; related instruction |
| Swing-Path Window | Driving | Fine Tune Your Golf Swing Shape with Alignment Sticks \| Titleist Tips | Titleist | https://www.youtube.com/watch?v=umKkps7yHuU | Metadata/relevance checked; playback and free access unverified; related instruction |
| Nine-Target Approach Practice | Approach | Hit Better Iron Shots with This Approach Strategy \| Titleist Tips | Titleist | https://www.youtube.com/watch?v=Dyzb7UrEE94 | Metadata/relevance checked; playback and free access unverified; related instruction |
| Iron Contact Line | Approach | Easy drill to strike your irons! | Rick Shiels Golf | https://www.youtube.com/watch?v=1KD3_cfS90w | Metadata/relevance checked; playback and free access unverified; related instruction |
| Carry-Distance Ladder | Approach | Dial in Your Wedge Distances with Mark Blackburn \| Titleist Tips | Titleist | https://www.youtube.com/watch?v=axtlmsy9K-A | Metadata/relevance checked; playback and free access unverified; related instruction |
| Club Selection and Carry Check | Approach | The Truth About the APPROACH Shot that Nobody Tells You | Golf Sidekick | https://www.youtube.com/watch?v=sJ6t1C6V3Ao | Metadata/relevance checked; playback and free access unverified; related instruction |
| Lag-Putt Distance Ladder | Putting | How to Control Distance on Long Putts with Brad Faxon \| Golf Tips \| Titleist | Titleist | https://www.youtube.com/watch?v=PckDowDswJU | Metadata/relevance checked; playback and free access unverified; related instruction |
| Short-Putt Gate | Putting | GOLF: Putting Gate Drill | Eric Cogorno Golf | https://www.youtube.com/watch?v=k9nN-FTM6eA | Metadata/relevance checked; playback and free access unverified; exact drill demonstration |
| Chip Landing Circle | Short game | How To Hit a High, Soft Landing Chip Shot (Easy Feel-Based Method) | Meandmygolf | https://www.youtube.com/watch?v=RozqP_Vd8FQ | Metadata/relevance checked; playback and free access unverified; related instruction |
| Pitching Distance Ladder | Short game | Short Pitch Shot Technique: The Cradle Drill Explained \| Titleist | Titleist | https://www.youtube.com/watch?v=at50JpJXSKk | Metadata/relevance checked; playback and free access unverified; related instruction |
| Up-and-Down Challenge | Short game | Master the Up and Down with this Drill from Cameron McCormick \| Titleist Tips | Titleist | https://www.youtube.com/watch?v=Yot-hnqhDfM | Metadata/relevance checked; playback and free access unverified; exact drill demonstration |
| Bunker Entry-Line Drill | Bunker play | Dial In Your Bunker Strike | Meandmygolf | https://www.youtube.com/watch?v=HaSA3IvRN34 | Metadata/relevance checked; playback and free access unverified; related instruction |
| Bunker Landing-Zone Ladder | Bunker play | How to Control Bunker Shot Distance \| Titleist Tips | Titleist | https://www.youtube.com/watch?v=4hHgAtBDiZo | Metadata/relevance checked; playback and free access unverified; related instruction |
| Safe-Target Dispersion Corridor | Penalties | When You Absolutely Need To Drive Your Golf Ball in the Fairway \| Titleist Tips | Titleist | https://www.youtube.com/watch?v=aYCa1vO_i4k | Metadata/relevance checked; playback and free access unverified; related instruction |
| Two-Target Decision Routine | Approach; penalties | Golf Course Management Strategy with Michael Breed \| Titleist Tips | Titleist | https://www.youtube.com/watch?v=eIxgLuKybVo | Metadata/relevance checked; playback and free access unverified; related instruction |

### Coverage totals and validation

- Total practice drills: **17**.
- Drills with complete direct-URL/video metadata and a button rendered by the automated card test: **17/17 (100%)**.
- Drills whose public playback and no-paid-subscription status have been verified: **0/17 (0%)**; **17** still require a human playback/access check. Accordingly, verified accessible-video coverage is not yet complete.

| Test name | Expected result | Actual result | Status | Issues identified |
|---|---|---|---|---|
| `test_every_library_drill_has_complete_supported_video_metadata` | Every one of the 17 drills has nonempty URL, title, instructor, metadata-check date, supported match type, and direct HTTPS YouTube watch URL. | Passed; checked all 17 library entries. | PASS — automated | Confirms metadata and URL format, not public playback or free access. |
| `test_every_drill_card_renders_and_opens_its_video_button` | Every library item, including drills not currently recommended, renders **Watch Practice Video** and calls the browser opener with its own URL. | Passed; rendered all 17 cards and invoked each callback with the browser opener mocked. | PASS — automated | Does not confirm visual appearance or an installed browser launching successfully. |
| `test_invalid_urls_and_browser_failures_are_reported` | Invalid URLs are rejected and browser-launch failures are surfaced. | Passed with mocked browser calls and message dialog. | PASS — automated | Does not test live network playback. |
| Complete automated unittest suite | Existing functionality and new video coverage pass. | `python3 -m unittest discover -s tests -v`: 93 tests ran; all passed. | PASS — automated | No external video URLs are opened during tests. |
| Python compilation and Pylance syntax checks | Python files compile and changed Python sources contain no syntax errors. | `python3 -m compileall -q .` passed; Pylance reported no syntax errors in `calculations/drills.py`, `screens/improvement_coach.py`, or `tests/test_recommendations.py`. | PASS — automated | Syntax checks do not prove player availability. |
| `git diff --check` | No whitespace errors occur in the patch. | Completed successfully. | PASS — automated | None observed. |
| Live button click, browser launch, playback and free-access checks | Each video opens and plays in a public browser without paid access. | Not completed; the integrated browser could not play the stream. | NOT VERIFIED — human check required | Confirm all 17 links manually, or replace any inaccessible/restricted video with a verified alternative. |

## Next Round Focus implementation follow-up

### Implementation and prioritization

- Added `calculations/next_round_focus.py` as the shared generator used by the Dashboard view model and Improvement Coach. Candidates come only from existing recommendation evaluations marked `recommendation`; existing thresholds, sample requirements, recommendation order, and practice-drill selection are unchanged.
- The generator creates at most one focus point per category, combines putting measures, and returns at most three supported points. It ranks candidates by normalized distance beyond the configured threshold (`max(0, signed_distance) / max(abs(threshold), 1.0)`), multiplied by sample support capped at twice the minimum sample, `1.25` for a valid worsening trend, and `1.10` for validated directional or penalty-category support. Existing recommendation order breaks ties.
- Each item includes its priority, title, supporting measurements and samples, threshold explanation, actionable on-course strategy, and baseline-relative goal. Goals use rates for mixed 9-/18-hole play; penalty goals use penalty strokes per hole. Club distances may inform approach planning but are not described as carry distance.
- The Coach renders a forest-green, champagne-accented section above existing recommendations and changes its subtitle for zero through three points. The Dashboard shows the same generated points with goals and a **View Improvement Coach** button. Both screens recalculate from current saved records when refreshed/reopened; no schema or online dependency was added.
- Added regression coverage for empty/insufficient data, 1–3 points, category de-duplication, deterministic order, normalized severity/sample/trend prioritization, putting combination, missing versus zero, mixed round lengths, directional evidence, handedness neutrality, penalty categories, club-distance context, and record lifecycle parity between Dashboard and Coach. Added a screen-level mocked-widget test for the Coach focus section. Updated two existing Coach lifecycle fakes to account for the new section call.

### Example output from test data

The following is produced by the suite's synthetic three-round fixture with all recommendation categories eligible; it demonstrates that fewer than all candidate categories may be selected and that goals use individual baselines:

| Priority | Focus point | Example goal |
|---|---|---|
| 1 | Give yourself a makeable putt | Aim to finish above the recorded 0.0% up-and-down success baseline; compare rates on 9-hole or 18-hole rounds. |
| 2 | Get safely onto the green | Aim to finish above the recorded 0.0% sand-save success baseline; compare rates on 9-hole or 18-hole rounds. |
| 3 | Take enough club | Aim to finish above the recorded 16.7% greens-in-regulation baseline; compare rates on 9-hole or 18-hole rounds. |

These are synthetic test values, not a claim about a user's game.

### Automated results

| Test name | Expected result | Actual result | Status | Issues identified |
|---|---|---|---|---|
| `.venv/bin/python -m pytest -q` | Complete existing suite plus new focus regressions pass. | 107 tests passed and 130 subtests passed. | PASS — automated | No test warnings or failures remained. System `python3` does not have pytest installed; the project environment's pytest executable was used. |
| `python3 -m unittest tests.test_next_round_focus -q` | Focus calculation, rendering, and screen parity regressions pass. | 14 tests passed. | PASS — automated | UI test uses mocked widgets; it does not prove rendered geometry. |
| Existing Coach save/edit/delete refresh tests | Existing recommendation outputs still refresh and remain available. | The focused existing lifecycle tests passed after their screen fakes were updated for the new Coach section. | PASS — automated | Live application lifecycle not manually exercised. |
| `python3 -m compileall -q app.py screens database calculations tests` | All application and test Python files compile. | Completed successfully. | PASS — automated | None observed. |
| Pylance diagnostics for changed Python files | No new syntax or type diagnostics in the focus generator, changed screens/view model, or tests. | Pylance returned no diagnostics for the changed production files and tests after the test-widget fixture cleanup. | PASS — static analysis | Does not verify runtime widget layout. |
| `git diff --check` | No whitespace errors in the patch. | Completed successfully after the implementation and documentation edits. | PASS — automated | None observed. |
| Manual Dashboard/Coach parity, resizing, navigation, and scrolling | Both screens render consistently and remain usable at normal/narrow window sizes. | Not performed; no GolfIQ window was running in the available desktop session, and no UI workflow was launched. | NOT VERIFIED — manual | Verify in an isolated application session before submission; no actual screenshot captured. |

### Remaining limitations

- Interactive layout, normal/narrow window behavior, Dashboard navigation, actual screen-to-screen display parity, and physical mouse/trackpad scrolling remain unverified. Unit tests confirm the shared data path and mocked content, not live CustomTkinter geometry or physical gestures.
- No screenshots were captured; the existing README still flags the two genuine application screenshots required for submission.
- The priority score is a transparent ordering heuristic for already-eligible categories, not an estimate of strokes saved, a causal explanation, or a guarantee. A user may see zero, one, or two focus points when fewer than three categories qualify.
- No commit or push was made; changes remain on local `main` for review.
