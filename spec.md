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