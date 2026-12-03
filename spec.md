# Golf Performance Tracker – App Specification

## 1. Purpose

The purpose of this application is to help recreational golfers understand their golf performance and identify areas where they can improve.

Users will enter statistics from their golf rounds, including putting, driving distance, iron distances, accuracy, penalties, and other performance metrics.

The application will automatically calculate performance averages, identify strengths and weaknesses, and provide personalized recommendations to help golfers lower their scores.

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

Users will manually enter their golf statistics after completing a round.

**A. Round Information**
- Date of round.
- Golf course name.
- Number of holes played (9 or 18).
- Total score.

**B. Putting Statistics**
- Total putts.
- One-putts.
- Two-putts.
- Three-putts.
- Optional average first-putt distance.

**C. Driving Statistics**
- Average driving distance (yards).
- Longest drive (yards).
- Number of fairways hit.
- Number of fairways attempted.
- Driving miss direction (left, right, or short).
- Penalties resulting from driving mistakes.

**D. Iron and Approach Statistics**
- Greens in regulation (GIR).
- Number of greens attempted.
- Average distance for each iron.
- Longest distance for each iron.
- Approach shot accuracy.
- Common miss direction (left, right, short, or long).

**E. Short-Game Statistics**
- Number of chip shots.
- Successful up-and-downs.
- Bunker shots attempted.
- Successful sand saves.

**F. Penalties**
- Water penalties.
- Out-of-bounds penalties.
- Lost balls.
- Other penalty strokes.

## 4. Calculations

The application will automatically calculate the following statistics using the user's inputs.

| Calculation | Formula |
|---|---|
| Average score | Total scores / rounds played |
| Average putts | Total putts / holes played |
| Fairway accuracy | Fairways hit / fairways attempted x 100 |
| GIR percentage | Greens hit / GIR opportunities x 100 |
| Three-putt percentage | Three-putt holes / holes played x 100 |
| Driving average | Average of recorded driving distances |
| Iron distance averages | Average distance for each individual iron |
| Up-and-down percentage | Successful up-and-downs / attempts x 100 |
| Sand save percentage | Successful sand saves / bunker attempts x 100 |
| Average penalties | Total penalty strokes / rounds played |

The app will also analyze performance over multiple rounds to identify trends.

**Performance analysis:**
- Identify the golfer's strongest and weakest categories.
- Identify which statistics are improving or declining.
- Determine which areas contribute most to higher scores.
- Identify opportunities to reduce unnecessary strokes.

## 5. Outputs

The application will provide users with a personalized golf performance report.

**A. Performance Dashboard**
- Average overall score.
- Average putts per round.
- Average driving distance.
- Fairway accuracy percentage.
- Greens-in-regulation percentage.
- Average penalty strokes.
- Short-game performance.

**B. Performance Charts**
- Score progression over time.
- Putting performance over time.
- Driving distance and accuracy.
- Iron distances by club.
- Comparison of performance categories.

**C. Improvement Recommendations**

The application will automatically generate recommendations based on the user's statistics.

Examples:
- High putting averages: Recommend practicing lag putting and distance control.
- Low driving accuracy: Recommend focusing on driving consistency.
- Low GIR percentage: Recommend practicing iron accuracy and approach shots.
- High penalty strokes: Recommend improving course management.
- Low up-and-down percentage: Recommend practicing chipping and bunker shots.

**D. Historical Performance**
- View previous rounds.
- Compare statistics between rounds.
- Track improvement over time.
- Identify long-term performance trends.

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
- Video recording and swing analysis.

The application will focus exclusively on manually entered golf statistics and performance analysis.

## 7. Screens

The application will have five primary screens.

**Screen 1: Home / Dashboard**

The user sees this screen immediately after opening the application.

Displays:
- Overall golf performance summary.
- Average score.
- Average putts.
- Driving accuracy.
- Greens in regulation.
- Recent rounds.
- Biggest opportunities for improvement.

The user can navigate to other screens using a navigation menu.

**Screen 2: Enter New Round**

The user selects "Enter New Round" from the navigation menu.

The screen displays input fields organized into categories:
- Round information.
- Putting statistics.
- Driving statistics.
- Iron and approach statistics.
- Short-game statistics.
- Penalties.

The user enters their statistics and clicks "Save Round."

The application validates the information, saves the round, and updates the dashboard.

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
- Strengths and weaknesses.
- Comparisons between recent and previous rounds.

**Screen 5: Improvement Coach**

The user selects "Improvement Coach."

The application analyzes all recorded statistics and generates:
- The golfer's weakest performance categories.
- Areas with the greatest potential for improvement.
- Personalized practice recommendations.
- Suggested areas to prioritize during future practice sessions.

## 8. Platform and Structure

**Platform: Desktop application**

The application will be developed using Python and CustomTkinter.

CustomTkinter will provide a modern graphical interface while allowing the application to run locally on a computer.

The user will start the application through VS Code or a terminal using:

`python app.py`

**Project file structure:**

```text
Golf_Performance_Tracker/
│
├── app.py
│
├── screens/
│   ├── dashboard.py
│   ├── enter_round.py
│   ├── club_distances.py
│   ├── performance_analysis.py
│   └── improvement_coach.py
│
├── database/
│   ├── database.py
│   └── golf_data.db
│
├── calculations/
│   ├── statistics.py
│   └── recommendations.py
│
├── assets/
│   └── logo.png
│
└── requirements.txt
```

**File descriptions:**

- `app.py`: Starts the application and manages navigation between screens.
- `dashboard.py`: Displays overall performance statistics.
- `enter_round.py`: Allows users to enter and save golf round statistics.
- `club_distances.py`: Stores and displays individual club distances.
- `performance_analysis.py`: Calculates statistics and generates charts.
- `improvement_coach.py`: Generates personalized improvement recommendations.
- `database.py`: Manages the SQLite database and saves user information.
- `golf_data.db`: Stores recorded rounds, club distances, and performance data.
- `statistics.py`: Contains formulas and statistical calculations.
- `recommendations.py`: Contains the logic used to identify weaknesses and suggest improvements.
- `requirements.txt`: Lists the Python packages required to run the application.

**Overall Development Objective:** Build a functional, easy-to-use desktop application that allows golfers to record their performance, analyze their statistics, and receive meaningful recommendations to improve their golf game.

## 9. Validation Plan

The app will be tested by entering known golf data, comparing every displayed calculation with an independently calculated result, and exercising invalid or extreme inputs.

| What to test | What should happen | How we will know it worked |
|---|---|---|
| Launch the application with `python app.py` | The app opens locally, displays the dashboard, and exposes navigation to all five screens. | A tester can complete the startup command and navigate to each screen without an error or crash. |
| Enter a complete 18-hole round | The round can be saved and appears in the dashboard and historical round views. | The saved round has the entered date, course, score, putting, driving, approach, short-game, and penalty values; the round count increases by exactly 1. |
| Enter a complete 9-hole round | The app accepts the round and uses 9 holes as the denominator for applicable calculations. | The saved round records 9 holes, and the dashboard updates using 9-hole values without being treated as an 18-hole round. |
| Calculate average score | The app averages total scores across all recorded rounds. | For test rounds with totals of 80, 86, and 90, the dashboard reports an average score of 85.3. |
| Calculate average putts | The app divides total putts by holes played. | If 36 putts are entered over 18 holes, the app reports 2.0 putts per hole. |
| Calculate fairway accuracy | The app divides fairways hit by fairways attempted and multiplies by 100. | If 7 of 14 fairways are hit, the app reports 50.0% accuracy. |
| Calculate GIR percentage | The app divides greens hit by GIR opportunities and multiplies by 100. | If 12 of 18 greens are hit, the app reports 66.7%. |
| Calculate three-putt percentage | The app divides three-putt holes by holes played and multiplies by 100. | If 3 of 18 holes are three-putts, the app reports 16.7%. |
| Calculate driving and iron averages | The app averages only the recorded distances and maintains club-specific averages. | Independently calculated averages match every displayed average and longest distance in yards. |
| Calculate up-and-down percentage | The app divides successful up-and-downs by up-and-down attempts and multiplies by 100. | If 4 of 10 attempts succeed, the app reports 40.0%. |
| Calculate sand save percentage | The app divides successful sand saves by bunker attempts and multiplies by 100. | If 3 of 5 attempts succeed, the app reports 60.0%. |
| Calculate average penalties | The app divides total penalty strokes by rounds played. | For 6 penalties across 3 rounds, the dashboard reports 2.0 penalty strokes per round. |
| View the performance dashboard | The dashboard shows score, putts, driving, accuracy, GIR, penalties, and short-game summaries. | All required summary fields are present and match the known test data. |
| View performance charts and historical trends | The app plots score, putting, driving, iron, and category data over recorded rounds. | Charts contain the correct number of rounds and values, and increasing/decreasing trend tests change the trend indication in the correct direction. |
| Compare recent rounds | The app compares selected rounds and identifies strongest, weakest, improving, and declining categories. | A known set of category results matches the calculated comparison, with no category omitted or mislabeled. |
| Generate improvement recommendations | The app uses thresholds or rules to recommend practice in weak categories. | Test data producing high putts, low fairway accuracy, low GIR, high penalties, or low up-and-down success results in the corresponding specified practice recommendation. |
| Update club distances | The app saves average and longest distances for every listed club and recalculates comparisons. | Refreshing or reopening Club Distances shows the saved yards values and correct comparisons. |
| Save and reopen data | SQLite data persists across application sessions. | After closing and reopening the app, all rounds and club distances are present and unchanged. |
| Verify navigation | Every menu item opens the screen defined in the specification and only those five primary screens are listed. | Each navigation test ends on the correct screen, and no out-of-scope feature is exposed. |

### Negative and Break Tests

| What to test | What should happen | How we will know it worked |
|---|---|---|
| Leave required round fields blank | The app rejects the save and identifies the missing fields. | No partial or invalid round is stored, and the form remains usable after the error. |
| Enter text or symbols in numeric fields | The app rejects nonnumeric input without crashing. | A clear validation message appears and the database is unchanged. |
| Enter negative values | The app rejects negative scores, counts, distances, and penalties. | The save is blocked and no negative value reaches the dashboard or database. |
| Enter impossible counts | Examples include fairways hit above fairways attempted, GIR hits above opportunities, successful attempts above attempts, putts below zero, or 3-putts above holes played. | The app blocks the inconsistent round and explains which value is invalid. |
| Enter a number outside supported limits | Extremely large, fractional, or decimal values are rejected or handled within documented numeric limits. | No overflow, division error, or misleading chart value occurs; invalid values are not saved. |
| Enter 0 fairway, GIR, or bunker attempts | The app does not divide by zero and reports unavailable or 0.0% according to its implemented rule consistently. | No crash or `Infinity`/`NaN` result is displayed, and the behavior is documented. |
| Enter a very long course or club name | The app constrains or safely displays the text. | Text does not break, overlap, truncate unpredictably, or corrupt layout and database data. |
| Enter quotes, punctuation, or HTML-like text | The app stores and displays the text literally without executing formatting or code. | The text appears unchanged and no scripts or UI effects execute. |
| Save the first round with no historical data | The app initializes empty historical sections safely. | Dashboard values use the first round, charts show one valid point, and no missing-data crash occurs. |
| Open the app with no saved rounds or database records | The app creates or uses an empty database and displays a useful empty state. | The app starts without an error and prompts the user to enter a round. |
| Corrupt or delete the SQLite database | The app handles unavailable or malformed storage according to a defined recovery behavior. | The app does not crash with an unhandled exception and reports that data is unavailable or recreates a clean database without claiming preserved data. |
| Interrupt a save operation | The app does not leave duplicate, partial, or corrupted rounds. | Before and after database counts match, and an incomplete round cannot be reopened. |
| Remove or rename the required logo asset | The app starts without a missing-resource crash. | A default fallback or omitted asset is handled gracefully. |
| Repeatedly save, reopen, and update the same round | The app maintains stable counts and values. | Rounds are not duplicated, values update once, averages do not change unexpectedly, and each operation has a predictable database count. |
| Confirm out-of-scope behavior | Live GPS, sensor integration, course mapping, social features, official handicaps, and swing analysis are not presented as implemented features. | Manual entry remains the only supported workflow and automated or social claims do not appear in the UI or documentation. |

### Validation Success Criteria

The app is considered to pass the validation plan when all core positive tests produce independent numerical results that match the formulas in Section 4, all five screens are reachable and populate from saved data, invalid and break-test cases are blocked or handled without crashes, and no out-of-scope feature is falsely represented as implemented.