# Fantasy-Basketball-tracker
Purpose
This project asks how NBA game statistics can help fantasy basketball owners compare players while accounting for unusually high performances, participation, and game-to-game variability. Users enter their league's scoring settings to generate player rankings, compare trades, and visualize results.

The project emphasizes Fetch (obtaining NBA game logs) and Analyze (comparing performance and interpreting uncertainty). Its ratings describe historical performance under a chosen model; they are not guaranteed predictions.

Installation
Download and extract the repository, or clone it. Install Python and the required packages. The Windows examples below use Python 3.13:
py -3.13 -m pip install nba_api pandas matplotlib notebook
An existing Jupyter user can instead install the program dependencies in a notebook Code cell:
%pip install nba_api pandas matplotlib
If a package was just installed but cannot be imported, restart the notebook kernel.

Run with Jupyter
Keep the three Python files and your notebook in the same project folder.

Open PowerShell and run:
py -3.13 -m notebook
In Jupyter, open the project folder and create or open a Python notebook. Enter each command below in its own Code cell and press Shift + Enter.
1. Player rankings
%run NBA_Fantasy_BPC_Custom_Scoring.py
Enter your league's scoring settings. At each of the 15 prompts, press Enter in the input box to keep the displayed default. Wait for the NBA data to download.

The default season is 2026-27. To change it, edit SEASON near the top of the ranking file.
2. Graphs
After the rankings finish, run:
%run fantasy_bpc_graphs.py
The graph script needs reliable_players.csv and less_reliable_players.csv in the notebook's working folder. It shows three graphs and saves them as PNG images.
3. Trade evaluator
%run trade_evaluator_conservative.py
Choose the season and scoring settings, then wait for the download. Enter up to three players you are sending and up to three you are receiving, one name at a time. After entering at least one player on a side, press Enter at the next name prompt to finish that side.

The program shows each player's conservative value, average minutes, last five fantasy scores, and each side's total. A positive net value means you receive the higher total under this model.

Use the same season and scoring settings as the ranking program for comparable results. Settings are entered separately in each program.

Where results are saved
Results are saved relative to the notebook's working folder.
Program	Saved results
Rankings	reliable_players.csv, less_reliable_players.csv, reliable_conservative_rankings.csv, less_reliable_conservative_rankings.csv
Graphs	top10_players.png, player_reliability.png, player_consistency.png
Trade evaluator	A dated folder inside trade_results/ containing the trade summary, last five games, source game logs, and scoring settings


Re-running rankings or graphs replaces files with the same names. Save copies before comparing different scoring settings. The top-ten graphs use BPC order, not conservative-projection order.
How players are evaluated
- Fantasy points: Each game's statistics are multiplied by your league's scoring weights. DD, TD, and QD bonuses stack. Ejection penalties cannot be applied because these logs do not provide ejection data.
- BPC: Average fantasy points after removing games more than 10 points above the player's original average. Games exactly 10 above remain included.
- Conservative projection: BPC minus one population standard deviation, calculated using all games, including the removed high games.
- More reliable: Players who appeared in at least 60% of their latest team's games. Players below that cutoff are labeled less reliable.
The trade evaluator uses conservative projection as the player value. This is a cautious historical rating, not a guaranteed future score. Injuries, future roles, schedules, and replacement players are not included. Participation is approximate for traded players.
Data and optional injuries
Statistics come from NBA Stats through swar/nba_api, using regular-season LeagueGameLog data. Internet access is required for fresh rankings and trade evaluations.

For reproducibility, record the season, scoring settings, and download date used for your report. The trade evaluator saves its source data and settings; record ranking-run settings separately. New games can change results between runs.

Optional injury rankings require an injuries.csv file in the working folder with these columns:
player_id,player_name,status,expected_return
Supply actual NBA player IDs, injury statuses, and return estimates with their sources and dates. The ranking script uses previous-season BPC and saves injured_players.csv. It does not fetch injury updates. Without this input file, it skips injury rankings. The previous season defaults to 2025-26.
Common problems
- Missing package: Run %pip install nba_api pandas matplotlib in a notebook cell.
- Missing CSV: Run the ranking program first and keep the CSVs in the notebook's working folder.
- Cell shows [*]: Check for an input prompt or a download in progress.
- NBA timeout: Try again later. Previously saved CSVs can still be used to make graphs.
The project PDF contains the findings and verification evidence. Keep the original dated specifications and prompts in spec_history/.
