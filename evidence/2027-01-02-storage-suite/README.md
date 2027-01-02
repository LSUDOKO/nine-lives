# virtax's storage suite, with and without the patches

2 January 2027, GitHub's runners, [one run](https://github.com/LSUDOKO/nine-lives/actions/runs/53329777552) with three builds of virtax 0.1.30: [untouched](virtax.txt), [with patches 0001 to 0020](before.txt), and [with all 22](all.txt). Each ran two tests up to 24 times, four at once, and then the whole suite. The files have the lines that failed and the sums.

| Failed in the whole suite | Untouched | To 0020 | All 22 |
| --- | :---: | :---: | :---: |
| `a_region_written_over_and_over_keeps_the_log_near_what_its_map_reaches` | x | | x |
| `power_loss::a_freeze_after_a_failed_tail_was_ended_early_is_told_whole_after_a_stop` | x | | x |
| `power_loss::a_whole_copy_an_older_build_left_keeps_what_a_checkpoint_made_safe` | x | x | |
| `short_pool::a_pool_full_of_what_was_written_over_comes_free_by_itself` | x | x | x |
| `a_disk_short_of_room_has_its_cache_dropped_and_what_reads_fetch_is_not_kept_until_there_is_room` | | x | x |
| `stood_by::a_lost_workers_disk_is_taken_over_at_the_last_mark_and_never_past_it` | | x | |

The first four fail on untouched virtax too, so CI leaves them out. The fifth did not fail on untouched virtax in this one run. It passed with all 22 patches in [the pull request's run](https://github.com/LSUDOKO/nine-lives/actions/runs/53330191130), and CI keeps it. The last one is the fault that 0021 mends.
