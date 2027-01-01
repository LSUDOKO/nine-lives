# A run that failed because a clock jumped

`kills.json` is the record of the job `kills (nine, monitor, 100)` of [run 53113706356](https://github.com/LSUDOKO/nine-lives/actions/runs/53113706356) on main, as it was written.

All 100 kills were survived and no answer was lost, but the check "the other machine noticed every kill" failed: for more than half of the kills the record has no slow answer of the client at their time.

The slow answers are there, at another time. With the client's times as it told them, before the correction for drift, all 100 kills meet one when 291 ms are added. That number is the same from the first kill to the last, within 3 ms. So one of the two servers' clocks of the day jumped by 0.29 s against the other, after the clocks were compared and before the first kill. Which of the two it was the record does not say. The correction took the jump for a drift and spread it over the run.

`prove/kills` and its client now go by clocks that nobody sets. The checks are as strict as before.
