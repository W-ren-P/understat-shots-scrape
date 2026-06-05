# Understat shots scraper

Exports per-shot event data from [Understat](https://understat.com) into a single CSV file.

## Background

Older scrapers parsed `shotsData` embedded in each match page’s HTML. Understat stopped exposing that payload around late 2025. This script uses the site’s AJAX endpoint instead:

`https://understat.com/getMatchData/<match_id>`

No browser or Selenium is required.

## Output

Each row is one shot. Columns (in order):

`Shot_ID`, `Comp`, `Date`, `Time`, `Season`, `MatchID`, `MatchName`, `Home_team`, `Away_team`, `Home_or_away_team`, `Team`, `Minute`, `Player_assisted`, `Last_action`, `Player_ID`, `Player`, `Situation`, `Shot_type`, `xG`, `Result`, `Y_co_ord`, `X_co_ord`

The file is written as UTF-8 with BOM (`utf-8-sig`), which Excel opens cleanly. Filename pattern: `ustat_shots [YYYY-MM-DD].csv` (prefix is configurable).

## Requirements

- Python 3.10+
- `requests`, `beautifulsoup4`, `lxml`

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate   # macOS/Linux
pip install requests beautifulsoup4 lxml
```

## Usage

You need the Understat **match IDs** for the games you want (visible in match URLs, e.g. `https://understat.com/match/30460` → ID `30460`).

```bash
python understat_shots_scrape.py --first-match-id 26962 --last-match-id 26981
```

Optional flags:

| Flag | Default | Purpose |
|------|---------|---------|
| `--output-dir` | current directory | Where to save the CSV |
| `--output-prefix` | `ustat_shots` | Start of the output filename |
| `--delay` | `0.2` | Pause between requests (seconds) |

Example with a custom output folder:

```bash
python understat_shots_scrape.py --first-match-id 26962 --last-match-id 26981 --output-dir ./data
```

If `--first-match-id` is greater than `--last-match-id`, IDs are processed in descending order (useful when scraping from newest to oldest).

## Notes

- Match IDs with no shot data are skipped silently.
- Be considerate of Understat’s servers: keep `--delay` at a reasonable value and scrape only what you need.
- This project is not affiliated with Understat. Check their terms of use before scraping at scale.
- Do not commit large generated CSV files or any credentials to the repo.

## License

Add a license file (e.g. MIT) when you publish the repo if you want others to reuse the code.
