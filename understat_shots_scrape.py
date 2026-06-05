"""
Scrape per-shot data from Understat match pages into a CSV file.

Understat no longer embeds shot JSON in match HTML (as of late 2025). This script
uses the getMatchData AJAX endpoint instead of Selenium.
"""

from __future__ import annotations

import argparse
import codecs
import os
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

HEADER = [
    "Shot_ID",
    "Comp",
    "Date",
    "Time",
    "Season",
    "MatchID",
    "MatchName",
    "Home_team",
    "Away_team",
    "Home_or_away_team",
    "Team",
    "Minute",
    "Player_assisted",
    "Last_action",
    "Player_ID",
    "Player",
    "Situation",
    "Shot_type",
    "xG",
    "Result",
    "Y_co_ord",
    "X_co_ord",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Export Understat shot events for a range of match IDs to CSV."
    )
    parser.add_argument(
        "--first-match-id",
        type=int,
        required=True,
        help="First Understat match ID (inclusive).",
    )
    parser.add_argument(
        "--last-match-id",
        type=int,
        required=True,
        help="Last Understat match ID (inclusive).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
        help="Directory for the output CSV (default: current directory).",
    )
    parser.add_argument(
        "--output-prefix",
        default="ustat_shots",
        help="Filename prefix before the run date stamp (default: ustat_shots).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="Seconds to wait between match requests (default: 0.2).",
    )
    return parser.parse_args()


def scrape_match_ids(
    first_id: int,
    last_id: int,
    out_path: Path,
    delay: float,
) -> None:
    os.makedirs(out_path.parent, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "Mozilla/5.0"})

    if first_id > last_id:
        match_ids = range(first_id, last_id - 1, -1)
    else:
        match_ids = range(first_id, last_id + 1)

    with codecs.open(out_path, "w", encoding="utf-8-sig") as file_:
        file_.write(",".join(HEADER) + "\n")

        for match_id in match_ids:
            ajax_url = f"https://understat.com/getMatchData/{match_id}"
            try:
                ajax = session.get(
                    ajax_url,
                    headers={"X-Requested-With": "XMLHttpRequest"},
                    timeout=30,
                )
                ajax.raise_for_status()
                data = ajax.json()
            except Exception:
                continue

            shots = data.get("shots") or {}
            shots_h = shots.get("h") or []
            shots_a = shots.get("a") or []
            if not shots_h and not shots_a:
                continue

            comp = ""
            try:
                html = session.get(
                    f"https://understat.com/match/{match_id}", timeout=30
                ).text
                soup = BeautifulSoup(html, "lxml")
                breadcrumb = soup.find("ul", class_="breadcrumb")
                if breadcrumb:
                    parts = [p.strip() for p in breadcrumb.text.split("\n") if p.strip()]
                    if len(parts) >= 2:
                        comp = parts[1]
            except Exception:
                comp = ""

            sample = (shots_h[0] if shots_h else shots_a[0]) or {}
            raw_date = str(sample.get("date") or "")
            season_raw = str(sample.get("season") or "")
            h_team = str(sample.get("h_team") or "")
            a_team = str(sample.get("a_team") or "")
            h_goals = str(sample.get("h_goals") or "")
            a_goals = str(sample.get("a_goals") or "")
            match_name = f"{h_team} {h_goals}-{a_goals}{a_team}".strip()

            parts = raw_date.split(" ")
            date_token = parts[0] if parts else raw_date
            time_token = parts[1] if len(parts) > 1 else "00:00:00"
            hh = time_token.split(":")[0] if time_token else "00"
            mm = time_token.split(":")[1] if ":" in time_token else "00"
            time_out = f"{hh}:{mm}:00"

            if len(date_token) >= 10 and date_token[4] == "-" and date_token[7] == "-":
                yyyy, mm2, dd = date_token[0:4], date_token[5:7], date_token[8:10]
                date_out = f"{dd}/{mm2}/{yyyy} 00:00"
            else:
                date_out = f"{date_token} 00:00"

            season_out = season_raw
            try:
                y = int(season_raw)
                season_out = f"{y}-{str(y + 1)[-2:]}"
            except Exception:
                season_out = season_raw

            for shot in [*shots_h, *shots_a]:
                if not shot:
                    continue

                ha = str(shot.get("h_a") or "")
                team = h_team if ha == "h" else a_team

                player_assisted = shot.get("player_assisted")
                if player_assisted is None or player_assisted == "" or player_assisted == "None":
                    player_assisted = "No assist"

                last_action = shot.get("lastAction")
                if last_action is None or last_action == "" or last_action == "None":
                    last_action = "No last action"

                y_co_ord = str(shot.get("X") or "")
                x_co_ord = str(shot.get("Y") or "")

                file_.write(
                    ",".join(
                        [
                            str(shot.get("id") or ""),
                            comp,
                            date_out,
                            time_out,
                            season_out,
                            str(shot.get("match_id") or match_id),
                            match_name,
                            h_team,
                            a_team,
                            ha,
                            team,
                            str(shot.get("minute") or ""),
                            str(player_assisted),
                            str(last_action),
                            str(shot.get("player_id") or ""),
                            str(shot.get("player") or ""),
                            str(shot.get("situation") or ""),
                            str(shot.get("shotType") or ""),
                            str(shot.get("xG") or ""),
                            str(shot.get("result") or ""),
                            y_co_ord,
                            x_co_ord,
                        ]
                    )
                    + "\n"
                )

            time.sleep(delay)


def main() -> None:
    args = parse_args()
    stamp = time.strftime("%Y-%m-%d")
    out_path = args.output_dir / f"{args.output_prefix} [{stamp}].csv"
    scrape_match_ids(
        args.first_match_id,
        args.last_match_id,
        out_path,
        args.delay,
    )
    print(out_path)


if __name__ == "__main__":
    main()
