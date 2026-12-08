# Golf Performance Tracker – App Specification

## 1. Purpose

The purpose of this application is to help recreational golfers understand their golf performance and identify areas where they can improve.

Users will enter statistics from their golf rounds, including putting, driving distance, iron distances, accuracy, penalties, and other performance metrics.

The application will automatically calculate performance averages, identify improvement areas against explicit thresholds, and provide personalized recommendations to help golfers lower their scores.

The primary goal is to turn golf statistics into useful information that helps golfers make better decisions about what to practice.

## 2. Users

**Who will use the app?**

- Beginner and intermediate recreational golfers.
- Golfers who want to improve their scores and track their progress.
- Golfers who want to understand which parts of their game need the most improvement.

**What do users already know?**

- Basic golf terminology and scoring.
- How to keep track of their golf scores.
- Their approximate driving and iron distances.
- Basic statistics such as putts, fairways hit, and penalty strokes.

The app should be easy to use for someone who has never tracked detailed golf statistics before.

## 3. Inputs

Users will manually enter their golf statistics after completing a round. A round can be saved with only its date, hole count, and total score; all detailed statistics are optional. A blank value means "not recorded" and must not be treated as zero.

**Golfer preference**
- Optional handedness preference: right-handed or left-handed. It is stored separately from round history and may be left unset.

**A. Round Information**
- Date of round (required). Accept only zero-padded `MM/DD/YY`; map two-digit years to 2000–2099, validate actual calendar dates, and store internally as ISO `YYYY-MM-DD`.
- Golf course name (optional).
- Number of holes played (9 or 18; required).
- Total gross score (required).

**B. Putting Statistics**
- Total putts (optional, nonnegative whole number).
- Optional count of holes with zero, one, two, or three-or-more putts. If this distribution is entered, its counts must sum to the holes played; the three-or-more count is used for three-putt percentage.
- Optional average first-putt distance, in feet (ft).

**C. Driving Statistics**
- Optional average driving distance for the round (yards, yd), number of measured drives, and longest drive (yd). The drive count is required when the average is entered; the longest drive cannot be shorter than the average.
- Optional fairways hit and eligible fairway opportunities. An eligible opportunity is a tee shot on a par-4 or par-5 hole; par-3 tee shots are excluded. Fairways hit cannot exceed opportunities, and opportunities cannot exceed holes played.
- Optional most common driving miss direction (left, right, or short).
- Optional fairways missed left, right, and other. Entered counts are nonnegative whole numbers and cannot exceed fairways missed (eligible opportunities minus fairways hit). A complete three-direction breakdown must equal the number of missed fairways. Partial entries remain partial; blank directions are not treated as zero.

**D. Iron and Approach Statistics**
- Greens hit in regulation (GIR; optional count). Every completed hole is one GIR opportunity, so the count cannot exceed holes played. A separate opportunity count is not entered.
- Optional common approach miss direction (left, right, short, or long). Approach shot accuracy is excluded from the initial release because approach attempts and outcomes are not collected.
- Optional greens missed left, right, short, long, and other. Entered counts are nonnegative whole numbers and cannot exceed missed greens (holes played minus GIR). A complete five-direction breakdown must equal the number of missed greens. Directional counts require GIR to be recorded.
- Optional typical ball-flight classification per round: straight, push, pull, slice, hook, fade, or draw.
- Club distances are maintained separately on the Club Distances screen, not entered as round statistics.

**E. Short-Game Statistics**
- Optional number of chip shots.
- Optional up-and-down attempts and successes. An attempt is a hole where the golfer misses the green and tries to hole out in two strokes or fewer from off the green; a success is completing the hole in two or fewer strokes from there.
- Optional bunker visits and successful sand saves. One bunker visit is one opportunity; a sand save is successful when the golfer makes par or better after playing from a bunker.

**F. Penalties**
- Optional penalty strokes by primary cause: water, out of bounds, lost ball, or other. Record strokes, not incidents, and assign each penalty stroke to exactly one category. The category counts sum to total penalty strokes.
- Do not collect a separate driving-related penalty count in the initial release; it would duplicate strokes already assigned to a cause.

**Data entry and validation**
- Count fields accept nonnegative whole numbers. Distances accept nonnegative decimal values and are stored/displayed with their units (yd or ft).
- Enforce logical bounds: successes cannot exceed attempts; fairways hit cannot exceed fairway opportunities; GIR cannot exceed holes played; and recorded putting-distribution counts must sum to holes played.
- Paired values are entered together or left blank together: fairways hit/opportunities, up-and-down successes/attempts, bunker visits/sand saves, and average driving distance/measured-drive count. If any penalty category is entered, all categories must be entered; use zero for a confirmed none.
- Directional miss counts are optional, nonnegative whole numbers. If any fairway miss count is entered, fairways hit and fairway opportunities are required; if any green miss count is entered, GIR is required. Partial directional breakdowns may be saved only when their entered total does not exceed the known misses. Complete breakdowns must match the applicable missed-fairway or missed-green count.
- Zero is a recorded value; blank is unavailable. Do not substitute zero for missing data.
- The form should let users enter the required round details first and add optional statistics progressively.
- Scores are whole-number stroke counts no lower than the number of holes played. Total putts cannot exceed gross score. If a putting distribution is entered, total putts cannot be less than the minimum implied by that distribution. Reject non-finite numeric values; do not impose arbitrary physical-distance caps.
- Every displayed distance includes its US customary unit (yd or ft); stroke and opportunity counts are labeled; percentages include `%`. Display averages and percentages to one decimal place, counts as whole numbers, and retain full precision for calculations.

## 4. Calculations

The application will automatically calculate the following statistics using the user's inputs.

| Calculation | Formula |
|---|---|
| Average score by round length | Total scores / rounds played, calculated separately for 9-hole and 18-hole rounds |
| Average score per hole | Total score / total holes across rounds with a recorded score |
| 18-hole-equivalent score | Average score per hole x 18; used when comparing rounds of different lengths |
| Average putts per round | Total putts / rounds with recorded putts, reported separately by round length |
| Putts per hole | Total putts / total holes in rounds with recorded putts |
| Fairway accuracy | Fairways hit / eligible fairway opportunities x 100 |
| GIR percentage | Greens hit in regulation / holes played in rounds with recorded GIR x 100 |
| Three-putt percentage | Holes with three-or-more putts / holes played with a recorded putting distribution x 100 |
| Driving average | Sum of (round average driving distance x measured drives) / total measured drives |
| Club distances | User-maintained average and longest distance per club on the Club Distances screen; these are not inferred from round data |
| Up-and-down percentage | Successful up-and-down attempts / recorded attempts x 100 |
| Sand save percentage | Successful sand saves / recorded bunker visits x 100 |
| Penalties per round | Total penalty strokes / rounds with recorded penalties, reported separately by round length |
| Penalties per hole | Total penalty strokes / total holes in rounds with recorded penalties |
| 18-hole-equivalent penalties | Penalties per hole x 18; used when comparing rounds of different lengths |

Only rounds with a recorded value for a metric contribute to that metric's calculation. Show the number of contributing rounds or opportunities with each aggregate. If a percentage denominator is zero or unavailable, display "N/A" rather than 0%, Infinity, or NaN.

**Directional miss analysis and configuration**
- Calculate fairway miss percentages from complete per-round breakdowns of left, right, and other. Calculate green miss percentages from complete per-round breakdowns of left, right, short, long, and other.
- A round contributes only when every count for that breakdown is recorded and the counts equal that round's applicable missed opportunities. Missing directional values are never imputed as zero; partial breakdowns are validated and persisted but excluded from percentage/tendency aggregates.
- Return counts, percentages, number of complete contributing rounds, number of classified misses, and an explicit insufficient-data or balanced status.
- Default tendency requirements are configurable in `calculations/statistics.py`: at least 3 complete rounds and 10 classified misses, with a leading direction accounting for at least 55.0% and leading the next direction by at least 15.0 percentage points. If those evidence requirements are met but the dominance rule is not, report no dominant direction rather than a tendency.
- Summarize explicitly recorded typical ball flight by counts and percentages; do not impute blank ball flights.
- For drill selection only, the putting category identifies a frequent-three-putt pattern at 10.0% or higher after at least 18 holes with a recorded putting distribution. These configurable drill-selection values do not create a new recommendation category or change the putting recommendation threshold/sample requirement.
- These directional-pattern rules do not change the six initial recommendation thresholds or sample requirements listed below.

The app will also analyze performance over multiple rounds to identify trends. Compare up to the latest five valid observations with up to the five valid observations immediately before them, using non-overlapping windows; show a trend only when each period contains at least three observations. Do not compare raw values with different units or rank unlike metrics on one scale.

**Performance analysis:**
- Identify improvement areas by comparing a metric with its stated threshold, not by comparing unlike units. Do not label a category a strength merely because it did not cross a weakness threshold; a positive target must be defined for that label.
- Identify which statistics are improving or declining using the trend rule above. Show insufficient data when the rule is not met.
- Highlight measurable stroke-reduction opportunities, such as penalty strokes and three-or-more-putt holes. Round-level statistics do not establish that a category caused a score change, so do not claim causation.
- Identify opportunities to reduce unnecessary strokes.

**Initial recommendation rules**

Recommendations are based on recorded values only. These initial thresholds are configurable in the recommendations module and are not presented as universal golf benchmarks:
- More than 2.0 putts per hole, after at least 3 rounds with recorded putting.
- Fairway accuracy below 40%, after at least 20 eligible fairway opportunities.
- GIR percentage below 25%, after at least 20 recorded holes.
- More than 1.0 penalty stroke per 18-hole equivalent, after at least 3 rounds with recorded penalties.
- Up-and-down percentage below 30%, after at least 10 attempts.
- Sand save percentage below 20%, after at least 10 bunker visits.

If a minimum sample requirement is not met, display "Not enough data yet" instead of a recommendation or strength/weakness label. Directional trends are evaluated separately from these fixed recommendation thresholds.
Show all triggered recommendations without ranking unlike metrics against each other; no cross-category impact score is defined in the initial release.

**Next Round Focus prioritization:** This separate, on-course game-plan feature may rank up to three distinct categories, but it does not change recommendation eligibility, threshold rules, recommendation-card order, or practice-drill selection. A focus candidate is allowed only when its existing category evaluation has status `recommendation`; at most one focus point is produced per category, with related putting evidence combined into one point. Thus, Next Round Focus does not manufacture priorities when evidence is insufficient or no recommendation threshold is met.

For focus ordering only, use a deterministic score: normalized threshold severity is the nonnegative distance beyond the category threshold divided by `max(abs(threshold), 1.0)`; sample support is `min(2.0, contributing_sample / minimum_sample)`; multiply by `1.25` when the existing valid trend calculation shows worsening in that category and by `1.10` when a supported directional or penalty-category pattern exists. Multiply these factors, sort descending, and break ties in the existing recommendation rule order. Trends count only when both existing non-overlapping windows contain at least three observations; directional support uses only validated complete breakdowns. Do not compare raw unlike units, estimate strokes saved, or state that a metric caused a score change.

Each focus point includes its priority, concise title, supporting statistics and sample, threshold-based explanation, on-course strategy, and a measurable goal relative to the golfer's own baseline. Goals use rates for mixed 9-hole/18-hole rounds; penalty goals use penalties per hole, not fixed 18-hole counts. Club distances may inform approach planning but are not assumed to be carry distances. The Dashboard preview and Improvement Coach details use the same generator, and reloading either screen recalculates from current records. Empty or insufficient data produces a helpful message rather than a fabricated weakness.

## 5. Outputs

The application will provide users with a personalized golf performance report.

**A. Performance Dashboard**
- Average overall score, showing 9-hole and 18-hole averages separately and an 18-hole-equivalent value for mixed-round comparisons.
- Average putts per round, separated by round length, and putts per hole.
- Average driving distance.
- Fairway accuracy percentage.
- Greens-in-regulation percentage.
- Average penalty strokes per round by round length and per 18-hole equivalent.
- Short-game performance.
- Display dates as `MM/DD/YY` while retaining ISO dates for storage and chronological sorting.
- Show the licensed Augusta National 12th-hole photograph in `assets/golf_header.jpg` across the full width of the rounded Dashboard hero, with a forest-green fallback when the image is unavailable or cannot be loaded. Crop proportionally without a gradient; place the heading, subtitle, recorded-round count, and most recent date in a solid forest-green information panel directly below the photograph. The panel adjusts its height naturally and stacks statistics at narrow widths.
- Prioritize compact scoring, weighted driving, fairway-accuracy, and putting-per-hole KPIs; include normalized score history, sample-aware performance bars, and an Improvement Coach shortcut.

**B. Performance Charts**
- Score progression over time.
- Putting performance over time.
- Driving distance and accuracy.
- Iron distances by club.
- Metric comparisons with each measure shown in its own labeled scale; do not rank or combine unrelated units.
- Keep chart axes, tick labels, gridlines, and date labels inside the available canvas area; adapt date-label density to the chart width.

**C. Improvement Recommendations**

The application will automatically generate recommendations based on the user's statistics and the initial rules in Section 4. It will show the applicable metric, threshold, and sample size; it will not characterize insufficient data as good or bad.

Triggered recommendation cards also show any sufficiently supported directional pattern, an explanation of the threshold decision, possible practice factors clearly labeled as hypotheses rather than diagnoses, and 2 or 3 relevant drills. Each drill includes its purpose, required equipment, ordered instructions, suggested repetitions or duration, and a measurable practice objective. Every drill in the reusable library has a direct public-video URL, title, instructor or organization, metadata-check date, and a match type distinguishing an exact demonstration from related instruction. Every displayed drill card offers a user-initiated **Watch Practice Video** browser button. URLs are validated as direct HTTPS YouTube watch links before display; no video is fetched or embedded during startup, and recommendations and offline calculations do not depend on video availability. Metadata/title and relevance checks do not prove playback in every region or subscription-free access; these require human verification. Drill selection is deterministic and uses the existing six categories; it does not rank unrelated metrics.

The reusable offline drill library in `calculations/drills.py` covers driving accuracy, clubface control, swing path, alignment, approach accuracy, iron contact, distance control, lag putting, short putting, chipping, pitching, bunker play, penalty reduction, and course management. Its named drills include Three-Lane Tee Gate, Alignment Stick Start Line, Clubface Start-Line Gate, Swing-Path Window, Nine-Target Approach Practice, Iron Contact Line, Carry-Distance Ladder, Club Selection and Carry Check, Lag-Putt Distance Ladder, Short-Putt Gate, Chip Landing Circle, Pitching Distance Ladder, Up-and-Down Challenge, Bunker Entry-Line Drill, Bunker Landing-Zone Ladder, Safe-Target Dispersion Corridor, and Two-Target Decision Routine. Directional driving suggestions use handedness and recorded ball flight only to offer possible factors to check; miss direction alone is not a confirmed swing diagnosis. When directional evidence is missing or insufficient, recommendations use general drills based on the existing performance statistics.

Examples:
- More than 2.0 putts per hole: Recommend practicing lag putting and distance control.
- Fairway accuracy below 40%: Recommend focusing on driving consistency.
- GIR percentage below 25%: Recommend practicing iron accuracy and approach shots.
- More than 1.0 penalty stroke per 18-hole equivalent: Recommend improving course management.
- Up-and-down percentage below 30%: Recommend practicing chipping and bunker shots.

**D. Next Round Focus**
- Show up to three concise, on-course priorities drawn only from categories that meet the existing recommendation criteria.
- Combine related putting measures; do not generate more than one focus point per category.
- Rank focus points with the deterministic normalized-severity, capped-sample, valid-worsening-trend, and validated-pattern method in Section 4. This ordering is separate from the non-ranked Improvement Coach recommendations and does not change thresholds.
- Include supporting metric values and samples, a brief reason, a practical on-course strategy, and a personal rate-based goal that works for either 9-hole or 18-hole play.
- Show fewer than three when fewer are supported. If none qualify, explain that more data or a currently supported metric is needed; do not invent weaknesses.
- Display the same generated points on the Dashboard and Improvement Coach. The Dashboard provides a compact preview and a **View Improvement Coach** button; the Coach shows the detailed section above practice recommendations.

**E. Historical Performance**
- View previous rounds.
- Compare statistics between rounds.
- Track improvement over time.
- Identify long-term performance trends.
- Edit or delete a saved round and see derived summaries recalculate.

## 6. Out of Scope

The following features will not be included in the initial version:

- Live GPS tracking during golf rounds.
- Automatic shot tracking through sensors or smartwatches.
- Golf course mapping.
- Real-time club recommendations during play.
- Social networking or connecting with other golfers.
- Online golf tournaments or competitions.
- Integration with golf watches or other golf applications.
- Official USGA/WHS handicap calculations.
- AI-powered coaching or swing analysis.
- In-app video recording and swing analysis; external instruction links on practice drills are references only and do not analyze the golfer.

The application will focus exclusively on manually entered golf statistics and performance analysis.

## 7. Screens

The application will have five primary screens.

**Screen 1: Home / Dashboard**

The user sees this screen immediately after opening the application.

Displays:
- Overall golf performance summary with score and putt measures separated or normalized by round length as defined in Section 4.
- Driving accuracy.
- Greens in regulation.
- Recent rounds.
- Non-ranked recommendations for metrics that meet their thresholds.
- A compact Next Round Focus preview showing up to three eligible priorities and their measurable goals, with a shortcut to Improvement Coach.
- A rounded photographic hero with a 200–250 px-high proportional image crop above a forest-green information panel containing the heading, subtitle, and dynamic round statistics; the panel reflows at narrow widths.

The user can navigate to other screens using a navigation menu.

**Screen 2: Enter New Round**

The user selects "Enter New Round" from the navigation menu.
The New Round / Round History selector uses rounded, equal-width tabs: forest green with white text when selected, sage with forest-green text when unselected, and fairway green with white text on hover. Dropdown menus use forest-green backgrounds with white text and fairway-green hover states.

The screen displays input fields organized into categories:
- Round information.
- Putting statistics.
- Driving statistics.
- Iron and approach statistics.
- Short-game statistics.
- Penalties.

The user enters their statistics and clicks "Save Round."

The application validates the information, saves the round, and updates the dashboard.
Date entry accepts only zero-padded `MM/DD/YY`; two-digit years map to 2000–2099. The form defaults to today's date in that format and stores dates internally as ISO `YYYY-MM-DD`.

**Screen 3: Club Distances**

The user selects "Club Distances."

The screen displays a table of golf clubs, including:
- Driver.
- 3-wood.
- 5-wood.
- Individual irons.
- Pitching wedge.
- Sand wedge.
- Lob wedge.

The user can enter or update average and longest distances for each club.

The application displays a comparison of distances between clubs.

**Screen 4: Performance Analysis**

The user selects "Performance Analysis."

The screen displays:
- Detailed statistics.
- Performance charts.
- Historical trends.
- Threshold-qualified improvement areas; show strengths only when a positive target is explicitly defined.
- Comparisons between recent and previous rounds.
- Dates use `MM/DD/YY`; miss visualizations show classified counts and percentages, and trend states remain distinct from recommendation thresholds.

**Screen 5: Improvement Coach**

The user selects "Improvement Coach."

The application analyzes all recorded statistics and generates:
- A prominent Next Round Focus section above detailed recommendations, with up to three data-supported on-course priorities, supporting samples, explanations, strategies, and personal goals. The subtitle reflects the number supported; no weak-area claim is generated from missing data or below-minimum samples.
- Metrics that meet a recommendation threshold, with sample sizes and thresholds shown.
- Personalized practice recommendations and non-ranked cards containing the current metric, threshold, contributing sample, performance pattern, explanation, possible contributing factors, and 2 or 3 actionable drills with instructions and measurable goals.
- A right-/left-handed golfer preference stored separately from rounds and used only when tailoring possible driving factors; it can remain unset.
- A non-ranked list of practice areas; the golfer chooses what to prioritize.
- Recommendation cards are compact and collapsed by default, with independent toggles and Expand All / Collapse All controls.

All five screens support macOS trackpad and standard mouse-wheel scrolling over active content, including nested widgets. Wheel routing must not accumulate bindings, scroll inactive pages, or interfere with popup controls; manual scrollbar use remains available.

## 8. Platform and Structure

**Platform: Desktop application**

The application will be developed using Python and CustomTkinter.

CustomTkinter will provide a modern graphical interface while allowing the application to run locally on a computer.

The user will start the application through VS Code or a terminal using:

`python app.py`

The initial release is a single-user, local application. It does not require an account or cloud sync. Store rounds and the separate club-distance profile in SQLite (`golf_data.db`):
- A `rounds` record stores round identity, date, optional course, hole count, gross score, and nullable round statistics. One row represents one saved round.
- Penalty strokes are stored by round and primary cause, with one row per cause when the penalty section is recorded; the sum is the round's total penalty strokes.
- A `club_distances` profile stores one optional average and longest distance in yd per club. Club profile values are not round history.
- Use a stable round ID and enforce valid hole counts and nonnegative values at the storage boundary as well as in the form. Penalty rows reference their round through a foreign key; nullable columns distinguish missing statistics from recorded zeros.

Store entered values, including unknown values as null; calculate aggregates from saved records rather than persisting stale summaries. Saving or editing a round must be atomic. Users must be able to back up their data using SQLite's backup API or by copying the database while the app is closed.

Use backward-compatible SQLite migrations for directional miss counts, round-level ball flight, and the optional golfer-handedness preference. Migrations must add fields/tables without deleting, recreating, or overwriting saved rounds, penalties, club distances, or preferences. Existing rounds receive null values for newly introduced optional round fields.

**Project file structure:**

```text
Golf_Performance_Tracker/
│
├── [runtime] golf_data.db       # Created in the launch working directory; do not commit user data
├── app.py
│
├── screens/
│   ├── dashboard.py
│   ├── dashboard_data.py
│   ├── enter_round.py
│   ├── club_distances.py
│   ├── performance_analysis.py
│   ├── performance_analysis_data.py
│   ├── improvement_coach.py
│   ├── chart_utils.py
│   ├── date_format.py
│   ├── hero_image.py
│   └── theme.py
│
├── database/
│   ├── database.py
│
├── calculations/
│   ├── drills.py
│   ├── next_round_focus.py
│   ├── statistics.py
│   └── recommendations.py
│
├── assets/
│   └── golf_header.jpg
│
├── tests/
│   └── ...
└── requirements.txt
```

**File descriptions:**

- `app.py`: Starts the application and manages navigation between screens.
- `dashboard.py`: Displays Dashboard summaries, the responsive hero, and recent rounds; `dashboard_data.py` prepares its metric values.
- `enter_round.py`: Allows users to enter and save golf round statistics.
- `club_distances.py`: Stores and displays individual club distances.
- `performance_analysis.py`: Renders analysis panels and charts; `performance_analysis_data.py` assembles their data.
- `improvement_coach.py`: Displays personalized recommendations and practice drills supplied by the calculation modules.
- `database.py`: Manages the SQLite database and saves rounds and the club-distance profile.
- `golf_data.db`: Runtime SQLite data file created in the application's launch working directory. It contains recorded rounds and club distances; it is user data and must not be committed.
- `assets/golf_header.jpg`: Dashboard hero photograph, attributed in `README.md` and used under CC BY 2.0. The GolfIQ wordmark is rendered as interface text; there is no separate `logo.png` asset.
- `statistics.py`: Contains formulas and statistical calculations.
- `recommendations.py`: Contains the threshold-based logic used to suggest improvements.
- `next_round_focus.py`: Builds the shared Dashboard/Coach game plan from existing recommendation evaluations, trends, directional evidence, and optional club-distance context; it does not alter recommendation eligibility.
- `requirements.txt`: Lists the Python packages required to run the application.
- `date_format.py`: Parses and formats user-facing dates while preserving ISO values for database storage and sorting.

The bundled hero image is Ryan Schreiber's “Hole 12 - Golden Bell” photograph, sourced from Flickr through Wikimedia Commons. The Commons file page identifies the image as CC BY 2.0, which permits sharing and adaptation with attribution, a license link, and notice of changes. GolfIQ crops the photograph proportionally at runtime; attribution and source links are recorded in `README.md`. The image is not an official Augusta National or Masters logo.

### Implemented details, deviations, and outstanding submission items

The following notes clarify differences between the original design descriptions and the inspected implementation:

- **Wordmark and hero asset:** An earlier file-tree reference to `logo.png` does not match the application. The navigation wordmark is rendered as interface text, and the only bundled image asset is `assets/golf_header.jpg`, used as the Dashboard hero photograph with a forest-green fallback.
- **Database location:** `Database()` defaults to `golf_data.db` relative to the process working directory. The runtime database is not a checked-in file under `database/`; it contains local user records and must not be committed.
- **Date validation boundary:** The Enter New Round form enforces zero-padded `MM/DD/YY` input and converts it to ISO `YYYY-MM-DD`. The database API uses ISO dates for storage and can accept those canonical dates directly; the strict display/input format is enforced at the form boundary.
- **Single-user scope:** The implementation is local SQLite storage with manually entered statistics. Cloud sync, external golf-statistics datasets, official handicap calculation, live GPS/shot tracking, course mapping, social features, and swing diagnosis remain out of scope.
- **Screenshots:** The assignment requires at least two genuine screenshots of the working application, but none are currently tracked. `assets/golf_header.jpg` is a course photograph, not an application screenshot. Capture and add genuine screenshots after desktop validation.
- **Manual verification:** Automated tests do not verify live widget rendering, window resizing, app-session workflows, or physical mouse/trackpad gestures. These checks remain outstanding as recorded in `validation-report.md`; they must not be treated as passed.

No other intentional feature deviations were identified in this documentation review. The detailed intended behavior and acceptance cases remain in Sections 3–7 and the Validation Plan below.

**Overall Development Objective:** Build a functional, easy-to-use desktop application that allows golfers to record their performance, analyze their statistics, and receive meaningful recommendations to improve their golf game.

## 9. Validation Plan

The app will be tested by entering known golf data, comparing every displayed calculation with an independently calculated result, and exercising invalid or extreme inputs.

| What to test | What should happen | How we will know it worked |
|---|---|---|
| Launch the application with `python app.py` | The app opens locally, displays the dashboard, and exposes navigation to all five screens. | A tester can complete the startup command and navigate to each screen without an error or crash. |
| Enter round dates | The form defaults to today and accepts only zero-padded `MM/DD/YY`; invalid calendar dates and other formats are rejected, while saved dates remain ISO internally. | Tests cover zero padding, the 2000–2099 two-digit year rule, leap years, invalid dates, display formatting, and ISO persistence/sorting. |
| Read and operate form controls | The round-view tabs and dropdown menus use high-contrast states from the GolfIQ palette. | Selected and hovered tabs have white text on green, unselected tabs have forest-green text on sage, popup options have white text on forest green/fairway green, and the selector has no gray border. |
| Enter a complete 18-hole round | The round can be saved and appears in the dashboard and historical round views. | The saved round has the entered date, optional course, score, putting, driving, approach, short-game, and penalty values; the round count increases by exactly 1. |
| Enter a complete 9-hole round | The app accepts the round and uses 9 holes as the denominator for applicable calculations. | The saved round records 9 holes, and the dashboard updates using 9-hole values without being treated as an 18-hole round. |
| Calculate average score for same-length rounds | The app averages scores separately for 9-hole and 18-hole rounds. | For 18-hole test rounds with totals of 80, 86, and 90, the dashboard reports an average of 85.3 for 18-hole rounds. |
| Compare mixed-length scores | The app uses score per hole and its 18-hole equivalent, without mixing raw 9-hole and 18-hole scores. | A score of 45 over 9 holes and 90 over 18 holes both produce 5.0 strokes per hole and a 90-stroke 18-hole equivalent. |
| Calculate average putts | The app reports both putts per round by round length and total putts divided by holes for putts per hole. | If 36 putts are entered over 18 holes, the app reports 2.0 putts per hole. |
| Calculate weighted driving average | The app weights each round's average by its measured-drive count. | A 200 yd average from 2 drives and a 300 yd average from 1 drive produce 233.3 yd. |
| Calculate fairway accuracy | The app divides fairways hit by fairways attempted and multiplies by 100. | If 7 of 14 fairways are hit, the app reports 50.0% accuracy. |
| Calculate GIR percentage | The app divides greens hit by holes played in rounds with recorded GIR and multiplies by 100. | If 12 of 18 greens are hit, the app reports 66.7%. |
| Calculate three-putt percentage | The app divides holes with three-or-more putts by holes with a recorded putting distribution and multiplies by 100. | If 3 of 18 holes have three-or-more putts, the app reports 16.7%. |
| Calculate driving and club distances | The app weights round driving averages by measured-drive counts and keeps the separate club profile user-maintained. | Independently calculated driving averages match the weighted result, and every profile distance is shown in yd. |
| Calculate up-and-down percentage | The app divides successful up-and-downs by up-and-down attempts and multiplies by 100. | If 4 of 10 attempts succeed, the app reports 40.0%. |
| Calculate sand save percentage | The app divides successful sand saves by recorded bunker visits and multiplies by 100. | If 3 of 5 visits result in a sand save, the app reports 60.0%. |
| Calculate average penalties | The app reports per-round averages by round length and a per-hole / 18-hole-equivalent average for mixed lengths. | For 6 penalty strokes across 3 recorded 18-hole rounds, the dashboard reports 2.0 strokes per round and per 18-hole equivalent. |
| Migrate directional statistics | Existing databases are upgraded without losing rounds, penalties, club profiles, or null-versus-zero distinctions. | Open a copy of a legacy database, verify its old records are unchanged, verify new optional fields are null, and successfully save/reopen new directional values. |
| Validate directional miss counts | Entered counts are nonnegative whole numbers, cannot exceed missed opportunities, and complete breakdowns equal the round's miss count. | Invalid partial/complete breakdowns are rejected before saving; valid complete and partial counts persist unchanged. |
| Calculate directional miss tendencies | Only complete breakdowns contribute, with configurable minimum rounds/misses and dominance thresholds. | Missing and partial records do not become zero; percentages and samples match independent counts; tests cover insufficient, balanced, and dominant left/right/short/long patterns. |
| Save golfer preference and ball flight | Handedness is an optional profile preference; ball flight is an optional round field. | Right/left/unset preference and each supported ball flight persist across reopen; invalid classifications are rejected. |
| Select actionable practice drills | Triggered categories receive relevant structured drills without changing the existing six thresholds. | Tests verify putting, driving (left/right and handedness), approach (short/long), short-game, bunker, and penalty drill selection; missing direction data falls back to general drills. |
| Show curated drill videos | Every library drill has complete metadata for a direct HTTPS YouTube watch URL and a **Watch Practice Video** button; metadata marks exact demonstrations versus related instruction. | Automated tests iterate through the complete drill library, validate all required metadata and URL formats, render every drill card including currently unrecommended drills, and invoke each mocked button callback. Human checks must confirm video playback and no-paid-subscription access; metadata checks alone do not prove either. |
| Refresh personalized practice plans | Drill cards use current round data and handedness after save, edit, or deletion. | Isolated-database lifecycle tests verify directional patterns, recommendation state, and selected drills change after edits and return to insufficient data after deletion. |
| Generate and rank Next Round Focus | Show up to three distinct, actionable priorities only for currently eligible recommendation categories, ordered deterministically without estimating strokes saved. | Tests cover 0–3 priorities, tie stability, category de-duplication, combined putting evidence, threshold severity, sample support, supported worsening trends/patterns, rate-based mixed-round goals, and safe use of miss/penalty/profile context. |
| Keep Dashboard and Coach focus consistent | Both screens show identical priorities and update after a round is added, edited, or deleted. | Isolated-database integration tests compare both screen calculation paths across the round lifecycle; UI navigation and visible rendering still require manual verification. |
| View the performance dashboard | The dashboard shows score, putts, driving, accuracy, GIR, penalties, and short-game summaries. | Required metrics match known data or are explicitly shown as N/A or "Not enough data yet." |
| View and resize the Dashboard hero | The hero shows a full-width course photograph above a forest-green information panel; missing images use a forest-green photograph fallback. | The Canvas image is proportionally cropped without a gradient, the photo has rounded top corners, the panel has rounded bottom corners, live statistics remain unclipped and stack when narrow, and both sections remain scrollable. |
| View performance charts and historical trends | The app plots score, putting, driving, iron, and category data with units and appropriate scales. | Charts contain the correct observations and values, and increasing/decreasing trend tests change the trend indication in the correct direction. |
| Resize and read charts | Chart labels and axes remain legible as the window changes size. | Automated chart-layout tests verify plot margins, five distinct y-axis ticks, chronological date labels, and reduced date-label density; manual resizing verifies the visual result. |
| Compare recent rounds | The app compares each metric's latest five valid observations with up to five immediately preceding, non-overlapping observations and labels direction only when both periods have at least three observations. | Known increasing and decreasing data produces the correct direction; insufficient data is labeled and no unlike-unit metrics are ranked against each other. |
| Generate improvement recommendations | The app uses thresholds or rules to recommend practice in weak categories. | Test data producing high putts, low fairway accuracy, low GIR, high penalties, or low up-and-down success results in the corresponding specified practice recommendation. |
| Apply recommendation sample limits | The app withholds labels and recommendations until each metric meets its specified minimum sample size. | Below the minimum, the metric is labeled "Not enough data yet"; at or above the minimum, the documented threshold is applied. |
| Handle missing and zero values | The app distinguishes blank values from recorded zero and excludes blank values from only the affected metric. | A blank metric does not become zero; a zero-denominator percentage displays N/A and never causes an error. |
| Display units and precision | Distances show yd or ft, stroke counts and opportunity counts are labeled, and percentages show %. | Average and percentage values display to one decimal place; counts remain whole numbers. |
| Apply penalty attribution | Each penalty stroke is assigned to one cause and there is no separate duplicate driving-penalty count. | The total equals the sum of mutually exclusive penalty categories and is not double-counted. |
| Update club distances | The app saves average and longest distances for every listed club and recalculates comparisons. | Refreshing or reopening Club Distances shows the saved yards values and correct comparisons. |
| Save and reopen data | SQLite data persists across application sessions. | After closing and reopening the app, all rounds and club distances are present and unchanged. |
| Edit and delete a round | Changes are saved atomically and all calculated summaries recalculate from the updated records. | Reopening the app shows the edit or deletion once, and no stale or duplicate aggregates remain. |
| Back up local data | Users can create a valid SQLite backup while preserving the original database. | The backup can be opened as a database and contains the rounds and club profile that existed at backup time. |
| Verify navigation | Every menu item opens the screen defined in the specification and only those five primary screens are listed. | Each navigation test ends on the correct screen, and no out-of-scope feature is exposed. |
| Scroll each screen | Trackpad and mouse-wheel input scrolls only the active page under nested widgets, after navigation, and after expanding content. | Manual tests confirm all five pages reach their bottoms without excessive scrolling or interference with dropdowns; scrollbar dragging still works. |

### Negative and Break Tests

| What to test | What should happen | How we will know it worked |
|---|---|---|
| Leave required round fields blank | The app rejects the save and identifies missing date, hole count, or total score. Optional statistics may remain blank. | No partial or invalid round is stored, and the form remains usable after the error. |
| Enter text or symbols in numeric fields | The app rejects nonnumeric input without crashing. | A clear validation message appears and the database is unchanged. |
| Enter negative values | The app rejects negative scores, counts, distances, and penalties. | The save is blocked and no negative value reaches the dashboard or database. |
| Enter impossible counts | Examples include fairways hit above eligible opportunities, GIR above holes played, successes above attempts, a putting distribution that does not sum to holes played, or total putts below its distribution's minimum. | The app blocks the inconsistent values and explains which value is invalid. |
| Enter incomplete paired statistics | Enter only one value from a required pair, or enter only some penalty categories. | The app rejects the partial group and requests the missing paired value or penalty categories; users enter zero for a confirmed none. |
| Enter a score below the number of holes | The app rejects a gross score that is less than the number of holes played. | The round is not saved and the score field is identified as invalid. |
| Enter invalid numeric formats or magnitudes | Fractional counts, non-finite values, and values beyond logical bounds are rejected; decimal distances are accepted. | No overflow, division error, or misleading chart value occurs; invalid values are not saved. |
| Enter zero fairway opportunities or bunker visits | The app does not divide by zero and reports N/A for the percentage. GIR uses holes played as its denominator. | No crash or `Infinity`/`NaN` result is displayed, and zero is not confused with missing data. |
| Enter a very long course or club name | The app constrains or safely displays the text. | Text does not break, overlap, truncate unpredictably, or corrupt layout and database data. |
| Enter quotes, punctuation, or HTML-like text | The app stores and displays the text literally without executing formatting or code. | The text appears unchanged and no scripts or UI effects execute. |
| Save the first round with optional statistics omitted | The app initializes historical sections safely and shows unavailable metrics as N/A or "Not enough data yet." | Recorded metrics use the first round, omitted metrics are not shown as zero, and no missing-data crash occurs. |
| Open the app with no saved rounds or database records | The app creates or uses an empty database and displays a useful empty state. | The app starts without an error and prompts the user to enter a round. |
| Audit the complete drill-video library | Every existing practice drill has one relevant direct video link and its button opens that URL. | Automated full-library coverage tests validate metadata, URL format, rendered button and callback for every drill. Separately, a human must verify public playback and access without a paid subscription; never infer these from metadata alone. |
| Handle insufficient or unsupported focus evidence | Never create focus points from missing values, invalid/partial patterns, insufficient recommendation samples, or a category that no longer crosses its threshold. | Tests cover empty and one-round data, blank versus recorded zero, partial penalty breakdowns, and refreshed recommendation eligibility; no focus point appears for unsupported categories. |
| Reject an invalid drill-video URL or unavailable browser | Unsupported hosts, non-HTTPS URLs, non-video/search URLs, and failed browser launches are rejected with a user-visible error. | Unit tests confirm the browser is not called for invalid URLs and browser-launch failures are reported; no external request is made by the test suite. |
| Corrupt or delete the SQLite database | The app handles unavailable or malformed storage according to a defined recovery behavior. | The app does not crash with an unhandled exception and reports that data is unavailable or recreates a clean database without claiming preserved data. |
| Interrupt a save operation | The app does not leave duplicate, partial, or corrupted rounds. | Before and after database counts match, and an incomplete round cannot be reopened. |
| Remove or rename `assets/golf_header.jpg` | The app starts without a missing-resource crash and the Dashboard hero uses its forest-green fallback. | Automated image-loader tests cover missing/unreadable hero images; no separate logo asset is required because the wordmark is rendered as text. |
| Repeatedly save, reopen, and update the same round | The app maintains stable counts and values. | Rounds are not duplicated, values update once, averages do not change unexpectedly, and each operation has a predictable database count. |
| Confirm out-of-scope behavior | Live GPS, sensor integration, course mapping, social features, official handicaps, and swing analysis are not presented as implemented features. | Manual entry remains the only supported workflow and automated or social claims do not appear in the UI or documentation. |

### Validation Success Criteria

The app is considered to pass the validation plan when all core positive tests produce independent numerical results that match the formulas in Section 4, all five screens are reachable and populate from saved data, invalid and break-test cases are blocked or handled without crashes, and no out-of-scope feature is falsely represented as implemented.


## Team Responsibilities and Collaboration Plan

All team members will contribute to the development of GolfIQ through a shared GitHub repository. Each team member will be responsible for specific features while also participating in testing, troubleshooting, and overall project development.

All members will use VS Code and their individual GitHub accounts to make changes, commit code, and push updates to the shared repository. Commit history will document each member's contributions throughout the project.

### Team Member Responsibilities

#### Doug Jenkins – Dashboard and Performance Analysis

- Develop the main application dashboard.
- Build performance statistics and visualizations.
- Implement calculations for average scores, putting, driving accuracy, and greens in regulation.
- Help integrate individual features into the main application.
- Test overall application functionality.

#### Robert Coffie – Round Entry and Database

- Develop the new round entry screen.
- Create input forms for golf statistics.
- Implement the SQLite database.
- Develop functionality for saving, editing, and retrieving golf rounds.
- Ensure user inputs are properly validated and stored.

#### Brayden Allen – Club Distances and Improvement Coach

- Develop the club distance tracking screen.
- Implement average and longest distance calculations for individual clubs.
- Develop the improvement recommendation system.
- Create personalized practice recommendations based on performance statistics.
- Test recommendation accuracy and functionality.

### Recorded implementation contributions

The following summaries are based on authored commits in this repository and the corresponding individual prompt logs; the assignment responsibilities above describe ownership areas and are not claims of exclusive authorship.

- **Doug Jenkins:** Dashboard and Performance Analysis work, shared statistics/trend and chart integration, and validation documentation (including commits `c0720d8`, `498bb36`, `8f4a211`, and `f140cd9`).
- **Robert Coffie:** Round-entry and SQLite persistence/validation work, including database, CRUD, and form validation changes (including commits `4b9ad4b` and `b84ddfd`).
- **Brayden Allen:** Club-distance and Improvement Coach/recommendation work, shared layout/theme integration, and Dashboard hero/date/chart/scrolling improvements (including commits `a74aeaa`, `9a310fd`, and `251cb47`).

### Shared Team Responsibilities

All team members will:

- Regularly commit and push their work to the shared GitHub repository.
- Use their individual GitHub accounts so contributions are properly documented.
- Prompt AI coding assistants independently to help develop and troubleshoot assigned features.
- Review and test other team members' work.
- Communicate regularly about progress, challenges, and integration.
- Help resolve bugs and ensure all application features work together.
- Contribute to the final testing and completion of the application.

### GitHub Collaboration Process

1. All team members clone the shared GitHub repository to their computers.
2. Each member works primarily on their assigned features and files.
3. Members commit changes regularly with clear descriptions of their work.
4. Members push their commits to the shared repository.
5. Team members review changes and resolve any conflicts before integrating features.
6. The team tests the complete application together to ensure all components function correctly.

### Overall Team Objective

Ensure that all three team members make meaningful contributions to the development of GolfIQ, with individual responsibilities clearly defined and collaboration maintained throughout the project.
