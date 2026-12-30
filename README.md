# GovSim prototype

This prototype replays Cardano's closed treasury withdrawals under other DRep thresholds. It reads real votes from the public Koios API and reports which outcomes would differ.

It is the first step of GovSim, an open-source simulator of Cardano's governance rules. The rules follow the specification in [arXiv:2607.11601](https://arxiv.org/abs/2607.11601).

## Run it

```
python3 -m govsim
```

The command checks the coded rule against every real outcome, replays thresholds from 51% to 80%, and writes `report/report.md` and `report/chart.svg`. It needs Python 3.9 or newer and no other packages.

The data is stored in `data/`, so the command runs without a network. To download the data again:

```
python3 -m govsim --fetch
```

To run the tests:

```
python3 -m unittest discover tests
```

## What is in the folder

| Path | What it holds |
| --- | --- |
| `govsim/rule.py` | The ratification rule for a treasury withdrawal |
| `govsim/activity.py` | Which DReps were active in each epoch |
| `govsim/fetch.py` | The download from Koios and the stored copy |
| `govsim/replay.py` | The check against real outcomes and the replay |
| `govsim/report.py` | The report and the chart |
| `data/` | Actions, vote totals, single votes and DRep voting power |
| `report/` | The latest report |
| `tests/` | Tests of the rule |

## Scope

The prototype covers treasury withdrawals and the DRep threshold. It holds votes fixed.

It excludes the other six action types, other parameters, and voters who change their vote when the rule changes. Those belong to the full GovSim work. The report lists its limits.

## Result

At a 75% DRep threshold, 43 of the 70 ratified treasury withdrawals had not reached the threshold when they closed. 28 of the 43 still had voting epochs left. The coded rule gives the real outcome for 109 of 109 closed withdrawals.

The DRep yes share is rebuilt from single votes, each DRep's voting power, and whether the DRep was active. It differs from Koios's own totals by at most 0.09 percentage points.

The full table, the chart and the limits are in [report/report.md](report/report.md).

## Authors

Nimrod Talmon (Ben-Gurion University) and Oghenekaro Elem (Parametrig).

## Licence

Copyright 2026 Nimrod Talmon and Oghenekaro Elem.

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).

The data in `data/` is public Cardano chain data, read through the Koios API.
