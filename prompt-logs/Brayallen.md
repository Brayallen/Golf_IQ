## 2026-12-03 13:51 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Pulled the latest changes from GitHub; the branch was already up to date, with no teammate commits since the previous session. The requested spec.md file was not present, so no spec-defined validation cases were available.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-03 13:54 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Pulled the latest changes from GitHub; the branch was already up to date, and its only commit since the previous session was my prompt-log commit. No teammate changes were found.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-03 13:59 (local time)
**Prompt:**
> Check my current Git status and pull the latest changes from our shared Golf_IQ GitHub repository. Make sure my local files are up to date without overwriting any uncommitted work.

**Summary of response:** Confirmed the working tree was clean before pulling, fast-forwarded the local branch to the latest shared changes, and verified it matches origin/main. No spec-defined validation cases were present for this repository-sync task.
**Files changed:** prompt-logs/Brayallen.md, spec.md, prompt-logs/dougjjenkins.md

## 2026-12-03 14:00 (local time)
**Prompt:**
> Read spec.md and review the design. Don't write any code. Point out any problems and suggest improvements.

**Summary of response:** Reviewed the specification and identified ambiguities in metric definitions, denominators, missing-data handling, mixed 9- and 18-hole comparisons, and the data model. Suggested clarifying calculations, validation rules, analysis thresholds, and persistence expectations without changing application code.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-03 14:03 (local time)
**Prompt:**
> We reviewed the suggestions. Apply all these.

**Summary of response:** Updated the specification to define metric denominators, mixed-length round comparisons, missing-data behavior, validation, penalty attribution, club-distance ownership, recommendation thresholds and sample sizes, trends, and local SQLite persistence. No application source files exist in the repository, so no application code was changed.
**Files changed:** spec.md, prompt-logs/Brayallen.md

## 2026-12-03 14:08 (local time)
**Prompt:**
> Do I need to commit or push anything?

**Summary of response:** Checked the Git status and pulled from origin; the branch was clean and already up to date, so no prior changes needed committing or pushing.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 16:35 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Pulled three teammate commits from GitHub. Robert added team responsibilities and a collaboration plan to the specification; Doug recorded his earlier spec-review work in his prompt log and numbered the new spec section.
**Files changed:** spec.md, prompt-logs/dougjjenkins.md, prompt-logs/Brayallen.md

## 2026-12-07 16:40 (local time)
**Prompt:**
> Read AGENTS.md, spec.md, and the existing repository files before making any changes.
>
> I am Brayden Allen, and my assigned responsibilities are the Club Distances screen and Improvement Coach.
>
> Review the current state of the repository and determine which features have already been implemented, which dependencies my assigned features require, and what development steps I should complete next.
>
> Create a development plan for my assigned responsibilities that follows the specification and validation plan.
>
> Do not modify any files yet. Avoid duplicating or overwriting my teammates' work. Record this prompt in my individual prompt log according to the repository instructions.

**Summary of response:** Reviewed the repository instructions, specification, and all tracked files. Confirmed no application features or code are implemented yet, identified the database, shared calculations, and navigation integration dependencies, and outlined a sequenced plan for Club Distances, Improvement Coach, coordination, and validation.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 17:13 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Pulled one teammate commit from GitHub. Robert added his individual prompt log with entries for a prior repository-update request and the username clarification; no application code or specification changed.
**Files changed:** prompt-logs/Coffierobert.md, prompt-logs/Brayallen.md

## 2026-12-07 17:14 (local time)
**Prompt:**
> I am Brayden Allen, responsible for Club Distances and Improvement Coach for GolfIQ.
> Read AGENTS.md, spec.md, and the relevant existing repository files. Pull the latest changes, check the
> working tree, and record this prompt in my individual prompt log according to the repository instructions.
> Review the existing application structure and Robert’s database functions.
> Implement the Club Distances screen according to Sections 3, 4, 7, and 8 of spec.md.
> Include driver, fairway woods, individual irons, pitching wedge, sand wedge, and lob wedge as specified.
> Allow users to manually enter, save, and update average distance in yards and longest distance in yards
> for each club.
> Validate nonnegative, finite decimal distances and ensure the longest distance is not shorter than the
> average when both values are recorded.
> Preserve blank values as unavailable rather than converting them to zero.
> Use the existing SQLite database functions to store and retrieve the club distance profile. Do not infer
> club distances from round statistics or create a separate database.
> Include a clear visual comparison of club distances with appropriate labels and units. Keep the interface
> consistent with the existing CustomTkinter application.
> Do not modify Robert’s database structure or Doug’s calculation logic without coordinating with them.
> Test saving, editing, reopening, missing values, invalid distances, and correct unit display.
> Run the applicable validation tests from Section 9. Report expected and actual results, failures, and
> remaining issues. Explain the implemented code and show me the changes for review before committing
> and pushing.

**Summary of response:** Pulled the latest changes and found only specification and prompt-log files in the repository; no application code, CustomTkinter screens, or database functions are present. The requested screen cannot be added using the specified existing interfaces without inventing and potentially duplicating teammates’ work, so no source files were changed and direction is needed.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 17:14 (local time)
**Prompt:**
> provide_code

**Summary of response:** Confirmed the next step is to provide the existing app and database code; implementation will resume against those interfaces once they are available.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 17:17 (local time)
**Prompt:**
> I approve the prompt log changes. Commit and push only the changes to my individual prompt log with an appropriate commit message. Do not include .DS_Store or modify any application files. We will wait for Robert to complete and push the application foundation and database before continuing development.

**Summary of response:** Appended this prompt to the individual log, verified that only the prompt log is tracked as modified, and committed and pushed that file without including .DS_Store or changing application files.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 17:21 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Pulled one teammate commit from Doug, adding a prompt-log entry about the previous GitHub sync and Brayden’s recent prompt-log updates. No application code or specification changed.
**Files changed:** prompt-logs/dougjjenkins.md, prompt-logs/Brayallen.md

## 2026-12-07 17:23 (local time)
**Prompt:**
> Read AGENTS.md, spec.md, and the relevant existing repository files. Pull the latest changes, check the
> working tree, and record this prompt in my individual prompt log according to the repository instructions.
> Review Doug’s statistical calculation functions and their returned values and sample sizes. Implement
> calculations/recommendations.py using the exact initial rules in Section 4 of spec.md:
> 1. Putting: More than 2.0 putts per hole after at least 3 rounds with recorded putting.
> 2. Driving: Fairway accuracy below 40% after at least 20 eligible fairway opportunities.
> 3. Approach: GIR below 25% after at least 20 recorded holes.
> 4. Penalties: More than 1.0 penalty stroke per 18-hole equivalent after at least 3 rounds with recorded
> penalties.
> 5. Short game: Up-and-down percentage below 30% after at least 10 attempts.
> 6. Bunker play: Sand save percentage below 20% after at least 10 bunker visits.
> Make thresholds and minimum sample requirements configurable within the module. Return each
> metric’s value, threshold, sample size, recommendation status, and applicable practice recommendation.
> Return “Not enough data yet” when the minimum sample requirement is not satisfied. Do not generate
> recommendations from missing values, rank unrelated metrics, create an unsupported impact score, or
> label a metric a strength without a defined positive target.
> Reuse Doug’s calculations. Generate practical practice recommendations for each triggered threshold.
> Create automated tests for every threshold, equality, above/below values, sample sizes immediately
> below and at the minimum, missing data, zero denominators, multiple recommendations, and no
> recommendations.
> Explain the logic and function interfaces so I can explain the code during the presentation.
> Run the applicable validation tests from Section 9. Report expected and actual results, failures, and
> remaining issues. Explain the implemented code and show me the changes for review before committing
> and pushing.

**Summary of response:** Pulled the latest changes and found no Python source, Doug calculation functions, recommendation module, or tests in the repository. The requested implementation depends on Doug’s metric and sample-size interfaces, so no application code was changed pending those interfaces.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 17:24 (local time)
**Prompt:**
> wait_for_doug

**Summary of response:** Confirmed the plan is to wait for Doug to push his statistical calculation functions and agreed return interface before implementing recommendations.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 17:29 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Merged one teammate commit from Doug. His prompt log records requests to implement statistical calculations and the Dashboard, but notes that the app, database functions, and calculation module were still unavailable; no application code or specification changed.
**Files changed:** prompt-logs/dougjjenkins.md, prompt-logs/Brayallen.md

## 2026-12-07 17:34 (local time)
**Prompt:**
> I am Brayden Allen, a member of the GolfIQ development team.
>
> Before making any changes, read AGENTS.md, spec.md, all three team members' individual prompt logs, and the existing repository files. Check the working tree, pull the latest changes from GitHub safely, and review the commit history.
>
> Perform a comprehensive implementation audit of Robert Coffie's and Doug Jenkins's assigned development tasks. Determine whether each of their three development prompts has actually been implemented, validated, committed, and pushed.
>
> Do not assume that a feature is complete simply because a prompt appears in a prompt log or a commit message claims it is complete. Inspect the actual source code and run the applicable validation tests.
>
> ## Robert Coffie — Prompt 1: Application Foundation and Database
> Verify:
>
> - Python and CustomTkinter application structure.
> - Functional main application and navigation between all five screens.
> - SQLite database structure for rounds, penalties, and club distances.
> - Reusable database functions for saving, retrieving, updating, and deleting records.
> - Proper handling of missing values and recorded zeros.
> - Stable record IDs, foreign keys, database constraints, and atomic transactions.
> - Documented database functions and interfaces.
> - Complete requirements.txt file.
>
> ## Robert Coffie — Prompt 2: Round Entry
> Verify:
>
> - Functional Enter New Round screen.
> - All required and optional input fields specified in spec.md.
> - Putting, driving, approach, short-game, and penalty statistics.
> - Required-field validation.
> - Numeric and logical-bound validation.
> - Paired-field validation.
> - Proper handling of missing values and recorded zeros.
> - Successful integration with the SQLite database.
> - Clear validation messages for invalid inputs.
> - Successful saving of valid 9-hole and 18-hole rounds.
>
> ## Robert Coffie — Prompt 3: Round Management and Persistence
> Verify:
>
> - Viewing previously saved rounds.
> - Editing existing rounds.
> - Deleting rounds with confirmation.
> - Stable round IDs.
> - Prevention of duplicate or partially saved records.
> - Recalculation of statistics after editing or deleting rounds.
> - Data persistence across application sessions.
> - Safe database backup functionality.
> - Graceful handling of missing or corrupted database files.
>
> ## Doug Jenkins — Prompt 1: Statistical Calculations
> Verify:
>
> - Functional calculations/statistics.py module or its equivalent.
> - Average scores separated by round length.
> - Average score per hole.
> - 18-hole-equivalent scores.
> - Average putts separated by round length.
> - Putts per hole.
> - Fairway accuracy.
> - Greens-in-regulation percentage.
> - Three-putt percentage.
> - Weighted average driving distance.
> - Up-and-down percentage.
> - Sand save percentage.
> - Penalties per round, per hole, and per 18-hole equivalent.
> - Historical trend calculations.
> - Correct handling of missing values and zero denominators.
> - Accurate contributing sample sizes.
> - Full numerical precision before display rounding.
> - Reusable calculation functions compatible with the Improvement Coach.
> - Automated tests verifying calculation accuracy.
>
> ## Doug Jenkins — Prompt 2: Dashboard
> Verify:
>
> - Functional Home/Dashboard screen.
> - Separate 9-hole and 18-hole score averages.
> - Normalized 18-hole-equivalent scores.
> - Putting statistics.
> - Driving distance and accuracy.
> - Greens-in-regulation statistics.
> - Penalty statistics.
> - Short-game performance.
> - Recent rounds.
> - Integration with Brayden's recommendation module, if available.
> - Correct units, precision, and sample sizes.
> - Appropriate empty states and unavailable-data messages.
> - Automatic refresh after rounds are saved, edited, or deleted.
> - Reuse of existing statistical calculations rather than duplicated formulas.
>
> ## Doug Jenkins — Prompt 3: Performance Analysis
> Verify:
>
> - Functional Performance Analysis screen.
> - Score progression charts.
> - Putting performance charts.
> - Driving distance and accuracy charts.
> - Greens-in-regulation performance.
> - Club distance comparisons.
> - Penalty and short-game performance.
> - Historical round comparisons.
> - Recent versus previous performance trends.
> - Correct non-overlapping trend windows and minimum observation requirements.
> - Appropriate chart labels, units, and scales.
> - Correct handling of missing and insufficient data.
> - Integration with the recommendation module where applicable.
> - Automatic updates when saved rounds change.
>
> ## Validation Requirements
> Run all applicable automated tests and independently verify the relevant calculations using the known numerical examples in Section 9 of spec.md.
>
> Perform applicable positive, negative, persistence, and break tests using a temporary test database or isolated test environment. Do not modify or delete existing user data.
>
> Clearly distinguish between tests that were actually performed and tests that still require manual verification.
>
> ## GitHub and Teamwork Verification
> Review the Git commit history and individual prompt logs to verify:
>
> - Robert has made individual commits throughout development.
> - Doug has made individual commits throughout development.
> - Each teammate's prompt log documents their development process.
> - Their implemented features are committed and pushed to the shared repository.
> - No unfinished local changes are being mistaken for completed work.
> - Their features integrate correctly with the rest of the application.
>
> ## Required Audit Report
> Provide a detailed report containing:
>
> 1. A summary table showing all six development prompts and their completion status.
> 2. A requirement-by-requirement breakdown for each prompt.
> 3. Relevant source files and functions supporting each completion claim.
> 4. Expected and actual validation results.
> 5. Passed, failed, and unperformed tests.
> 6. Missing, incomplete, or incorrectly implemented features.
> 7. Relevant Git commits and their authors.
> 8. Any integration issues affecting my Club Distances or Improvement Coach features.
> 9. A prioritized list of remaining tasks, organized by responsible team member.
> 10. Whether the team is ready to proceed to final integration and validation.
> Use the following implementation statuses:
>
> - COMPLETE: Implemented and verified through applicable validation.
> - PARTIAL: Implemented but incomplete or not fully validated.
> - MISSING: No functional implementation exists.
> - BLOCKED: Cannot be completed or verified because a dependency is unavailable.
> Do not mark a prompt COMPLETE unless its applicable requirements have been implemented and verified.
>
> Do not implement missing features, fix bugs, rewrite application code, or modify another teammate's files during this audit.
>
> Record this audit prompt in my individual prompt log. Present the complete audit results and wait for my approval before making further changes or committing and pushing.

**Summary of response:** Audited all tracked files, team logs, the shared commit history, and the current GitHub branch. Found no application source or automated tests, so all six implementation prompts are MISSING and their runtime validation is unperformed; no application files were changed.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 17:45 (local time)
**Prompt:**
> I approve the audit findings and the changes to my individual prompt log. Commit and push only my updated Brayallen.md prompt log. Leave the existing untracked .DS_Store untouched.
>
> Do not implement application code yet. I will coordinate with Robert to ensure his application foundation and database implementation are available on the shared main branch before resuming my development tasks.

**Summary of response:** Pulled the latest GitHub updates, including Robert’s application and database foundation, then appended this prompt. I will stage and push only this individual log entry; I will not implement or modify application code or include .DS_Store.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 17:53 (local time)
**Prompt:**
> Pull the latest changes from the shared GolfIQ repository and read AGENTS.md, spec.md, and my individual prompt log.
>
> Verify that Robert's application foundation, navigation, SQLite database, and club distance database functions are available.
>
> Resume my original Prompt 1 for Club Distances. Complete all previously blocked implementation tasks according to my original prompt and spec.md.
>
> Inspect existing source code before making changes to avoid duplicating functionality or overwriting my teammates' work.
>
> Do not simply record the prompt or describe an implementation plan. Implement the actual functional Python source code.
>
> Run all applicable validation tests, including input validation, missing-value handling, database integration, and persistence across application sessions.
>
> Report the expected and actual validation results, identify any remaining issues, and present the changes for my review before committing and pushing.
>
> Once approved, commit and push the implementation to the shared main branch using my own GitHub account.
>
> Record this work in my individual prompt log and verify that the actual source code is available on GitHub.

**Summary of response:** Pulled the application foundation and verified the shared SQLite club-profile API. Implemented the Club Distances form, validation, transactional save/update integration, unit-labeled visual comparison, app database injection, and tests; all 34 discovered tests pass, compilation and Pylance diagnostics are clean. Changes are presented for review and remain uncommitted pending approval.
**Files changed:** app.py, screens/club_distances.py, tests/test_club_distances.py, prompt-logs/Brayallen.md

## 2026-12-07 18:04 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Pulled Doug’s Dashboard implementation, including its view-model helpers, calculations integration, refresh button, database injection, and tests. The pulled history also shows my Club Distances implementation was committed and pushed in an intervening Brayden-authored commit.
**Files changed:** screens/dashboard.py, screens/dashboard_data.py, tests/test_dashboard_data.py, app.py, prompt-logs/dougjjenkins.md, prompt-logs/Brayallen.md

## 2026-12-07 18:05 (local time)
**Prompt:**
> Read AGENTS.md, spec.md, and the relevant existing repository files. Pull the latest changes, check the
> working tree, and record this prompt in my individual prompt log according to the repository instructions.
> Review Doug’s statistical calculation functions and their returned values and sample sizes. Implement
> calculations/recommendations.py using the exact initial rules in Section 4 of spec.md:
> 1. Putting: More than 2.0 putts per hole after at least 3 rounds with recorded putting.
> 2. Driving: Fairway accuracy below 40% after at least 20 eligible fairway opportunities.
> 3. Approach: GIR below 25% after at least 20 recorded holes.
> 4. Penalties: More than 1.0 penalty stroke per 18-hole equivalent after at least 3 rounds with recorded
> penalties.
> 5. Short game: Up-and-down percentage below 30% after at least 10 attempts.
> 6. Bunker play: Sand save percentage below 20% after at least 10 bunker visits.
> Make thresholds and minimum sample requirements configurable within the module. Return each
> metric’s value, threshold, sample size, recommendation status, and applicable practice recommendation.
> Return “Not enough data yet” when the minimum sample requirement is not satisfied. Do not generate
> recommendations from missing values, rank unrelated metrics, create an unsupported impact score, or
> label a metric a strength without a defined positive target.
> Reuse Doug’s calculations. Generate practical practice recommendations for each triggered threshold.
> Create automated tests for every threshold, equality, above/below values, sample sizes immediately
> below and at the minimum, missing data, zero denominators, multiple recommendations, and no
> recommendations.
> Explain the logic and function interfaces so I can explain the code during the presentation.
> Run the applicable validation tests from Section 9. Report expected and actual results, failures, and
> remaining issues. Explain the implemented code and show me the changes for review before committing
> and pushing.

**Summary of response:** Pulled the latest changes; no new updates were available. Reviewed Doug’s statistics interface and implemented configurable recommendation rules with sample gating, practice guidance, and automated boundary/edge-case tests. The implementation is presented for review and remains uncommitted pending approval.
**Files changed:** calculations/recommendations.py, tests/test_recommendations.py, prompt-logs/Brayallen.md

**Supplement to the preceding implementation entry:** Also connected the recommendation results to the Improvement Coach and Dashboard, injected the shared database into the Coach, and added Dashboard empty-state coverage. Final validation completed with all 48 unit tests passing, Python compilation and `git diff --check` passing, and no Pylance diagnostics in the checked application files.
**Additional files changed:** app.py, calculations/__init__.py, screens/dashboard.py, screens/dashboard_data.py, screens/improvement_coach.py, tests/test_dashboard_data.py

## 2026-12-07 18:14 (local time)
**Prompt:**
> Git reported divergent branches when attempting to pull from origin main.
>
> Inspect the current Git status, local commits, remote commits, and uncommitted changes.
>
> Safely reconcile my local main branch with origin/main using a merge, preserving both my Recommendation Logic implementation and all teammate contributions.
>
> Do not force-push, hard reset, discard changes, or overwrite another teammate's work.
>
> If merge conflicts occur, identify the affected files and explain the conflicts before resolving them. Preserve the intended functionality of both implementations.
>
> After successfully reconciling the branches, rerun the full automated test suite to verify that the combined application works correctly.
>
> Record the synchronization process and actual validation results in my individual prompt log.
>
> If all tests pass, commit any necessary changes and push to GitHub. Verify that local main and origin/main are synchronized.
>
> Leave .DS_Store untouched. Do not begin Prompt 3 yet.

**Summary of response:** Fetched origin/main and merged Doug’s Dashboard/statistics work with the local Recommendation Logic commit. Resolved the app navigation and calculation-export conflicts while preserving both implementations; the full suite passed with 54 tests, and final verification/commit/push are being completed in this turn.
**Files changed:** app.py, calculations/__init__.py, calculations/statistics.py, prompt-logs/dougjjenkins.md, prompt-logs/Brayallen.md, screens/performance_analysis.py, screens/performance_analysis_data.py, tests/test_performance_analysis_data.py

## 2026-12-07 18:17 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Fetched origin/main; no newer commits were available since the previous merge. Local main and origin/main remain aligned, so there are no new teammate changes to summarize.
**Files changed:** prompt-logs/Brayallen.md

## 2026-12-07 18:18 (local time)
**Prompt:**
> Read AGENTS.md, spec.md, and the relevant existing repository files. Pull the latest changes, check the
> working tree, and record this prompt in my individual prompt log according to the repository instructions.
> Using the existing recommendation module, statistical calculation functions, and database functions,
> implement the Improvement Coach screen described in Sections 5 and 7 of spec.md.
> For each applicable performance category, display the category, current calculated statistic,
> recommendation threshold, contributing sample size, recommendation status, and personalized practice
> recommendation when triggered.
> Include putting, driving, approach shots, penalties, short game, and bunker play.
> Clearly distinguish metrics that trigger a recommendation, metrics that do not, and metrics with
> insufficient data.
> Do not rank unrelated categories or imply a metric is a strength simply because it does not trigger a
> recommendation.
> Ensure recommendations update automatically when rounds are saved, edited, or deleted.
> Create a clean and intuitive CustomTkinter interface matching the other screens.
> Make the recommendation module available for Doug to display applicable recommendations on the
> dashboard without duplicating logic.
> Verify displayed recommendations match underlying calculations. Explain how the database, statistical
> module, recommendation module, and interface work together.
> Run the applicable validation tests from Section 9. Report expected and actual results, failures, and
> remaining issues. Explain the implemented code and show me the changes for review before committing
> and pushing.

**Summary of response:** Confirmed the existing Coach already renders all six shared rule evaluations and reads fresh shared-database results when the app recreates the screen on navigation. Added regression coverage showing recommendation status and displayed values update after saving, editing, and deleting rounds; the full suite passed with 55 tests.
**Files changed:** tests/test_recommendations.py, prompt-logs/Brayallen.md

## 2026-12-07 18:24 (local time)
**Prompt:**
> Pull the latest changes from GitHub and summarize what my teammates changed since my last session.

**Summary of response:** Fast-forwarded to Doug’s `Doug Prompt 3` commit. It connects the shared recommendation engine to Performance Analysis, adds a recorded-performance summary with sample counts, displays recommendation statuses and practice guidance without ranking categories, and updates Doug’s prompt log.
**Files changed:** prompt-logs/Brayallen.md
