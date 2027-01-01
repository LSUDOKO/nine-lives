# Machines that went on outside their control group

Two jobs of [run 53115953123](https://github.com/LSUDOKO/nine-lives/actions/runs/53115953123) failed. No machine was lost in either.

## `everything`

[everything.json](everything.json) is its record. In four rounds every process of virtax was killed and both machines went on. The fifth kill did not meet them: the list of what it killed has neither their monitors nor their keepers, and both monitors wrote to their logs 11 s later.

The proof kills by control group, so after the fourth round the two machines were in none of virtax's. The record does not say how they left it. What the code allows is this: when every process of a service is dead, systemd takes the service's control group away. The new keeper, which the kernel module makes, joined the group that its monitor had been in, but did not look whether it could. If systemd was first, the keeper, and every monitor after it, stayed where the kernel makes processes, in no service's group.

What that costs: systemd no longer counts the machine to the service, and a limit that an operator sets on the service does not hold for it. virtax's own unit sets none on memory or processors, and a stop of the service leaves the monitors alone either way.

It is a fault of patch 0011, in this repository since the patch came, and in no release. The keeper now makes the group again if it is gone, says so in the monitor's log, and joins it. The test `a_group_that_was_taken_away_is_made_again` fails without the change and passes with it; there is no systemd in that test. `prove/everything` now checks after each round that monitor and keeper are in the group the machine began in, and that systemd's limits on it are what they were. Before, only a kill that missed could show it.

## `renewal`

[renewal.txt](renewal.txt) is what it said. The second machine changed monitors with a standstill of 23.9 ms, but the check inside the guest was done only after 10.8 s, over the limit of 10 s that the proof sets. `ninelives renew` stopped there and left the other machines alone, as it is to. Why the check took so long is not known. In the first machine it took 0.27 s.
