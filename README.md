# GolfIQ

GolfIQ is a local desktop application for recording golf rounds, reviewing performance statistics, maintaining a personal club-distance profile, and choosing practice recommendations. It uses Python, CustomTkinter, and SQLite; round data stays in the local `golf_data.db` database.

## Run the application

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

GolfIQ includes five screens: Dashboard, Enter New Round, Club Distances, Performance Analysis, and Improvement Coach. The Dashboard and analysis charts use saved data; club distances remain a separately maintained profile. Distances are shown in yards (yd) or feet (ft), as applicable.

## Dates

Enter dates only as zero-padded `MM/DD/YY`. Two-digit years are interpreted as 2000–2099 (`26` means 2026). Invalid calendar dates, including February 29 in a non-leap year, are rejected. Round dates are stored internally as ISO dates for compatibility and chronological sorting, while screens display `MM/DD/YY`.

## Dashboard image

The Dashboard loads `assets/golf_header.jpg` relative to the application files and uses a forest-green fallback if the image is unavailable or cannot be read. The hero combines a proportionally cropped photograph with a solid forest-green information panel beneath it. Only the photograph's top corners are rounded; it has no gradient overlay or text over the image. The panel displays the live round count and most recent date, and stacks the statistics at narrow widths. The bundled image is Ryan Schreiber's [“Hole 12 - Golden Bell” photograph](https://commons.wikimedia.org/wiki/File:Hole_12_-_Golden_Bell_(17070604070).jpg), originally published on [Flickr](https://www.flickr.com/photos/ryanschreiber/17070604070/), under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). Attribution: Ryan Schreiber, “Hole 12 - Golden Bell,” Flickr / Wikimedia Commons, CC BY 2.0; crop applied at runtime. GolfIQ is not affiliated with Augusta National Golf Club or the Masters and does not use their official logos.

## Scrolling and validation

The five screens support trackpad or mouse-wheel scrolling over active scrollable content while retaining manual scrollbars. Historical line charts use padded axes, labeled ticks, subtle gridlines, and date labels that adapt to the available width. Run the automated suite with:

```sh
python -m pytest -q
```

Application records are stored locally. Use the in-app database backup action before moving or replacing the database.
