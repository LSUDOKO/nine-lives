# Machines that went on outside their control group

Two jobs of [run 53115953123](https://github.com/LSUDOKO/nine-lives/actions/runs/53115953123) failed. No machine was lost in either.

## `everything`

[everything.json](everything.json) is its record. In four rounds every process of virtax was killed and both machines went on. The fifth kill did not meet them: the list of what it killed has neither their monitors nor their keepers, and both monitors wrote to their logs 11 s later.

The proof kills by control group, and after the fourth round the two machines were in none of virtax's. When every process of a service is dead, systemd takes the service's control group away. The new keeper, which the kernel module makes, joined the group that its monitor had been in, but did not look whether it could. If systemd was first, the keeper, and every monitor after it, stayed where the kernel makes processes: in no service's group, so without the service's limits on memory and processors, and out of reach of a stop of the service.

That is a fault of patch 0011, in the published code since it came. The keeper now makes the group again if it is gone, and joins that. systemd goes on with a group that it finds as it starts the service. The test `a_group_that_was_taken_away_is_made_again` fails without the change and passes with it. `prove/everything` now checks the group of each monitor and keeper after each round, where before only a kill that missed could show it.

## `renewal`

[renewal.txt](renewal.txt) is what it said. The second machine changed monitors with a standstill of 23.9 ms, but the check inside the guest was done only after 10.8 s, over the limit of 10 s that the proof sets. `ninelives renew` stopped there and left the other machines alone, as it is to. Why the check took so long is not known. In the first machine it took 0.27 s.
