# GolfIQ

GolfIQ is a local desktop application for recording golf rounds, reviewing performance statistics, maintaining a personal club-distance profile, and choosing practice recommendations. It is designed for beginner and intermediate recreational golfers who want to understand their game and choose useful practice areas.

The application uses Python, CustomTkinter, and SQLite. Round data and the separate club-distance profile are stored locally; no account or cloud sync is required. GolfIQ uses entered statistics and configurable thresholds; it does not provide official handicaps, live shot tracking, or swing diagnosis.

## Problem GolfIQ solves

Recreational golfers may keep scores without being able to see which parts of their game are consistently costing strokes. GolfIQ organizes manually recorded round statistics, calculates sample-aware trends and rates, and suggests relevant practice without treating missing data as zero or presenting unlike metrics as a ranking.

## Features

- Record, edit, review, and delete 9-hole and 18-hole rounds, including optional detailed statistics.
- View recent rounds, score and putting summaries, driving and accuracy measures, greens in regulation, penalties, and short-game metrics.
- Review chronological performance charts, trends, directional miss summaries, and contributing sample sizes.
- Maintain average and longest club distances separately from round history.
- Receive threshold-based, non-ranked practice recommendations and structured drills; optional handedness can tailor possible driving factors.
- Review a data-supported **Next Round Focus** game plan with up to three concise, measurable priorities shared by the Dashboard and Improvement Coach.
- Open a curated instructional video from every Improvement Coach practice drill; recommendation logic does not depend on video links.
- Keep records in a local SQLite database and create an in-app backup.

## Requirements and dependencies

- Python 3.10 or later with Tkinter/Tcl-Tk available.
- [CustomTkinter](https://pypi.org/project/customtkinter/) version 5.2 or later.
- [Pillow](https://pypi.org/project/pillow/) version 10 or later for the Dashboard photograph.
- SQLite is accessed through Python's standard-library `sqlite3` module.
- [pytest](https://pypi.org/project/pytest/) runs the automated test suite; install it separately with `python -m pip install pytest`.

The application package dependencies are listed in [`requirements.txt`](./requirements.txt).

## Installation and startup

From the repository root:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

GolfIQ opens to the Dashboard. The application creates `golf_data.db` in the current launch working directory. Back up or copy this database while the app is closed, or use the in-app backup action. Do not commit the database: it contains local user records.

## How to use GolfIQ

1. Use the left navigation to open Dashboard, Enter New Round, Club Distances, Performance Analysis, or Improvement Coach.
2. On **Enter New Round**, enter the round date as zero-padded `MM/DD/YY`, choose 9 or 18 holes, and enter the gross score. Other statistics are optional. Save the round; use **Round History** to edit or delete saved rounds or create a SQLite backup.
3. On **Club Distances**, enter an average and/or longest distance for each listed club. Distances are in yards (yd) and are stored separately from round history.
4. On **Performance Analysis**, review metric-specific charts, historical comparisons, trends, and sample-aware recommendations.
5. Review the **Next Round Focus** preview on the Dashboard or the detailed section at the top of **Improvement Coach**. Focus points appear only when current recommendation rules support them; fewer than three may be shown. Goals compare rates with your own recorded baseline, not a promise of results.
6. On **Improvement Coach**, review threshold-based, non-ranked practice areas. Handedness is optional and is used only to tailor possible driving factors; recommendation cards can be expanded independently or with **Expand All** and **Collapse All**.

GolfIQ distinguishes blank values from recorded zero. It calculates summaries from saved records, shows unavailable ratios as N/A, and displays dates as `MM/DD/YY` while retaining ISO `YYYY-MM-DD` dates in SQLite. Two-digit years are interpreted as 2000–2099.

## Dashboard image and attribution

The Dashboard loads `assets/golf_header.jpg` relative to the application files and uses a forest-green fallback if the photograph is unavailable or cannot be read. The rounded hero places a proportionally cropped photograph above a solid forest-green information panel; the panel reflows at narrower widths.

The bundled image is Ryan Schreiber's “Hole 12 - Golden Bell” photograph. The [Wikimedia Commons file page](https://commons.wikimedia.org/wiki/File:Hole_12_-_Golden_Bell_(17070604070).jpg) identifies Ryan Schreiber as the author, links the original [Flickr source](https://www.flickr.com/photos/ryanschreiber/17070604070/), and lists the image under [Creative Commons Attribution 2.0 Generic (CC BY 2.0)](https://creativecommons.org/licenses/by/2.0/). The Commons license record was checked on 2026-12-08; CC BY 2.0 permits sharing and adaptation with appropriate credit, a license link, and an indication of changes. GolfIQ applies a proportional crop at runtime. GolfIQ is not affiliated with Augusta National Golf Club or the Masters and does not use their official logos.

The GolfIQ navigation wordmark is rendered as interface text; the repository contains no separate `logo.png`.

## External resources

- [Python](https://www.python.org/) and [CustomTkinter](https://customtkinter.tomschimansky.com/) provide the application runtime and desktop interface.
- [SQLite](https://www.sqlite.org/) provides local database storage.
- The Dashboard photograph's author, source, and license are recorded above. GolfIQ does not use an external golf statistics dataset; calculations use values entered by the user.

Every practice drill has a direct YouTube watch URL and a **Watch Practice Video** button. Labels distinguish an exact drill demonstration from related instruction. Public YouTube title/channel metadata and drill relevance were checked on 2026-12-08. This check did not establish that each player is currently playable in every region or free of subscription/access restrictions; those checks remain outstanding. Opening a video requires an internet connection and an available browser; GolfIQ does not download or embed videos.

| Practice drill | Recommendation category | Video title | Instructor or organization | Video URL | Verification status |
|---|---|---|---|---|---|
| Three-Lane Tee Gate | Driving | Titleist Tips \| Driver Fairway Finder | Titleist | [Watch](https://www.youtube.com/watch?v=0MzGzW29Dhg) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Alignment Stick Start Line | Driving; penalties | Improve Your Aim with these Alignment Stick Drills \| Titleist Tips | Titleist | [Watch](https://www.youtube.com/watch?v=Q8Y44h_MKx0) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Clubface Start-Line Gate | Driving | FIX YOUR SLICE (FOREVER)- START WITH THE CLUBFACE | Rick Shiels Golf | [Watch](https://www.youtube.com/watch?v=k_t6NJHEqXM) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Swing-Path Window | Driving | Fine Tune Your Golf Swing Shape with Alignment Sticks \| Titleist Tips | Titleist | [Watch](https://www.youtube.com/watch?v=umKkps7yHuU) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Nine-Target Approach Practice | Approach | Hit Better Iron Shots with This Approach Strategy \| Titleist Tips | Titleist | [Watch](https://www.youtube.com/watch?v=Dyzb7UrEE94) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Iron Contact Line | Approach | Easy drill to strike your irons! | Rick Shiels Golf | [Watch](https://www.youtube.com/watch?v=1KD3_cfS90w) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Carry-Distance Ladder | Approach | Dial in Your Wedge Distances with Mark Blackburn \| Titleist Tips | Titleist | [Watch](https://www.youtube.com/watch?v=axtlmsy9K-A) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Club Selection and Carry Check | Approach | The Truth About the APPROACH Shot that Nobody Tells You | Golf Sidekick | [Watch](https://www.youtube.com/watch?v=sJ6t1C6V3Ao) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Lag-Putt Distance Ladder | Putting | How to Control Distance on Long Putts with Brad Faxon \| Golf Tips \| Titleist | Titleist | [Watch](https://www.youtube.com/watch?v=PckDowDswJU) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Short-Putt Gate | Putting | GOLF: Putting Gate Drill | Eric Cogorno Golf | [Watch](https://www.youtube.com/watch?v=k9nN-FTM6eA) | Metadata/relevance checked; playback and free access unverified; exact drill demonstration |
| Chip Landing Circle | Short game | How To Hit a High, Soft Landing Chip Shot (Easy Feel-Based Method) | Meandmygolf | [Watch](https://www.youtube.com/watch?v=RozqP_Vd8FQ) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Pitching Distance Ladder | Short game | Short Pitch Shot Technique: The Cradle Drill Explained \| Titleist | Titleist | [Watch](https://www.youtube.com/watch?v=at50JpJXSKk) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Up-and-Down Challenge | Short game | Master the Up and Down with this Drill from Cameron McCormick \| Titleist Tips | Titleist | [Watch](https://www.youtube.com/watch?v=Yot-hnqhDfM) | Metadata/relevance checked; playback and free access unverified; exact drill demonstration |
| Bunker Entry-Line Drill | Bunker play | Dial In Your Bunker Strike | Meandmygolf | [Watch](https://www.youtube.com/watch?v=HaSA3IvRN34) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Bunker Landing-Zone Ladder | Bunker play | How to Control Bunker Shot Distance \| Titleist Tips | Titleist | [Watch](https://www.youtube.com/watch?v=4hHgAtBDiZo) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Safe-Target Dispersion Corridor | Penalties | When You Absolutely Need To Drive Your Golf Ball in the Fairway \| Titleist Tips | Titleist | [Watch](https://www.youtube.com/watch?v=aYCa1vO_i4k) | Metadata/relevance checked; playback and free access unverified; related instruction |
| Two-Target Decision Routine | Approach; penalties | Golf Course Management Strategy with Michael Breed \| Titleist Tips | Titleist | [Watch](https://www.youtube.com/watch?v=eIxgLuKybVo) | Metadata/relevance checked; playback and free access unverified; related instruction |

## Screenshots

**Submission item still outstanding:** the repository does not yet contain screenshots captured from a current, working GolfIQ session. Add at least two genuine application screenshots (recommended: Dashboard and Enter New Round or Improvement Coach) after desktop validation. Do not substitute the bundled course photograph for an application screenshot.

## Team contributions

The summaries below are based on authored repository commits and individual prompt logs; they describe recorded contributions, not exclusive ownership.

- **Doug Jenkins:** Dashboard and Performance Analysis, statistics/trends and chart integration, and validation documentation (commits include `c0720d8`, `498bb36`, `8f4a211`, and `f140cd9`).
- **Robert Coffie:** Round entry, SQLite persistence and validation, CRUD/migration work, and related tests (commits include `4b9ad4b` and `b84ddfd`).
- **Brayden Allen:** Club Distances, Improvement Coach/recommendations/drills, Next Round Focus and its Dashboard/Coach integration, shared layout/theme integration, and Dashboard hero/date/chart/scrolling improvements (commits include `a74aeaa`, `9a310fd`, and `251cb47`; Next Round Focus is documented in the individual prompt log).

## Scrolling and validation

The five screens support mouse-wheel or trackpad scrolling over active scrollable content while retaining manual scrollbars. Historical line charts use padded axes, labeled ticks, subtle gridlines, and date labels that adapt to available width. Run the automated suite from the repository root:

```sh
python -m pytest -q
```

See [`validation-report.md`](./validation-report.md) for the Section 9 test matrix, automated results, and remaining manual verification items. Application records are stored locally; use the in-app database backup action before moving or replacing the database.

## Known limitations and outstanding submission items

- GolfIQ is single-user and local-only; it does not sync to a cloud service or import an external golf-statistics dataset.
- Scores and measurements must be entered manually. Official handicap calculations, live GPS or shot tracking, course mapping, social features, and swing diagnosis are out of scope.
- Recommendations and directional factors are practice guidance, not coaching diagnoses or causal explanations of a score.
- Next Round Focus ranks only currently eligible recommendations using a deterministic, normalized priority score. It does not estimate strokes saved, establish causation, or guarantee improvement; it may show fewer than three priorities or none.
- The repository currently has no screenshots of the running application. At least two genuine application screenshots are required for submission; the bundled course photograph is not a screenshot.
- The latest validation report marks interactive visual checks, window resizing, and physical mouse/trackpad scrolling as not yet verified.
