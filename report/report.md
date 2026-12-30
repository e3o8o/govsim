# Treasury withdrawals under other DRep thresholds

Data: 109 closed treasury withdrawals, epochs 566 to 675, read from the public Koios API on 30 December 2026.

## Result

At a 75% DRep threshold, 43 of the 70 ratified treasury withdrawals had not reached the threshold when they closed. They carry 351,065,859 ADA. 28 of them still had voting epochs left, so they could have gathered more votes.

| DRep threshold | Ratified, under it when they closed | Of those, voting time left | ADA in those | Expired, at or over it | ADA in those |
| --- | --- | --- | --- | --- | --- |
| 51% | 0 | 0 | 0 | 9 | 28,118,096 |
| 55% | 0 | 0 | 0 | 6 | 18,691,714 |
| 60% | 0 | 0 | 0 | 4 | 16,041,714 |
| 65% | 0 | 0 | 0 | 3 | 15,938,714 |
| 67% (today) | 0 | 0 | 0 | 0 | 0 |
| 70% | 9 | 6 | 40,956,618 | 0 | 0 |
| 75% | 43 | 28 | 351,065,859 | 0 | 0 |
| 80% | 59 | 39 | 468,653,719 | 0 | 0 |

![Outcomes that differ at each threshold](chart.svg)

The lowest DRep yes share among ratified withdrawals was 67.39%. Expired withdrawals with DRep support at or over 67%, stopped by the Constitutional Committee: 1.

## How the rule was checked

The coded rule gives the real outcome for 109 of 109 withdrawals.

The rule: DRep yes power divided by yes power plus no power is at least 67%, and at least two thirds of the seven committee members that did not abstain voted yes.

A second check rebuilt each action's yes power from single DRep votes and each DRep's voting power in the epoch the totals were counted in. It agrees with the stored total within 0.1% for 109 of 109 withdrawals.

## Limits

- Votes are held fixed. Under another threshold, voters and proposers would act differently.
- A ratified action closes when it passes. Its share is the share at that moment, which is why the table counts the actions with voting time left.
- The no power (DReps that voted no, active DReps that did not vote, and the no-confidence option) is taken from Koios totals. The prototype rebuilds only the yes power.
- The committee is counted as seven members for the whole period.
- The 109 withdrawals were submitted in 55 transactions. Withdrawals submitted together are not independent decisions.

## Run it

```
python3 -m govsim
```

The command uses the data stored in `data/`. Add `--fetch` to download it again.
