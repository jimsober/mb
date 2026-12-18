# Mille Bornes

Python 3 CLI implementation of the classic French card game **Mille Bornes**.

## Games

### Hotseat Multiplayer (`mb.py`)
* Pass-and-play for 2, 3, 4, or 6 human players (`python3 mb.py [2|3|4|6]`).

### 1 Player (`mb1p.py`)
* One human player (Player 1) against computer opponents (2, 3, 4, or 6 player game).
* 4 and 6 player games are 2 and 3 team games respectively (Player 1 teams up with a computer partner).
* Each player is dealt 6 cards.
* Each hand is to 1000 miles (4 players) or 700 miles (2, 3, or 6 players).
* Hands can be extended from 700 miles to 1000 miles (2, 3, or 6 players).
* Each game is to 5000 points.
* A shut-out is scored when you complete a trip and your opponents have 0 milestones.
* `mb1p.py` optionally takes one argument:
  * number of players (`2`, `3`, `4`, or `6`)

### Auto (`mb_auto.py`)
* Automated game computer vs computer (2, 3, 4, or 6 player game).
* Writes round-by-round and game winner results to `mb_<N>p_results.csv`.
* `mb_auto.py` optionally takes three positional arguments plus `--quiet` (`-q`):
  * number of players (`2`, `3`, `4`, or `6`)
  * number of games (integer greater than zero)
  * pause between hands flag (`Y`/`N`)
  * `--quiet` / `-q` to suppress turn-by-turn board output and print a summary

## Cards

Full 106-card deck (used for 4 and 6 player games; 2 and 3 player games remove one of each hazard for 101 cards):

### Safeties
* `[ET]` Extra Tank, 1
* `[PP]` Puncture-proof, 1
* `[DA]` Driving Ace, 1
* `[RW]` Right-of-Way, 1

### Remedies
* `[G ]` Gasoline, 6
* `[ST]` Spare tire, 6
* `[RP]` Repairs, 6
* `[EL]` End of Limit, 6
* `[R ]` Roll, 14

### Hazards
* `[OG]` Out of gas, 3 (2 in 2/3p)
* `[FT]` Flat tire, 3 (2 in 2/3p)
* `[A ]` Accident, 3 (2 in 2/3p)
* `[SL]` Speed limit, 4 (3 in 2/3p)
* `[S ]` Stop, 5 (4 in 2/3p)

### Distance
* `[2%]` 200, 4 (also accepts `200` at card prompt)
* `[1%]` 100, 12 (also accepts `100` at card prompt)
* `[75]` 75, 10
* `[50]` 50, 10
* `[25]` 25, 10

## Round Scoring
* Milestones played
* Each safety card played, 100
* All 4 safeties played, 300
* Each "coup fourre", 300
* Trip completed, 400
* Delayed action, 300
* Safe trip (no 200s), 300
* Extension, 200
* Shut-out, 500

## Running Tests
```sh
python3 -m unittest discover -s tests -v
```
