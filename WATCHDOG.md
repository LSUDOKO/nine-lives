# Frozen monitor acceptance plan

Freeze testing and deliberate regressions credit Keepsake. The predeclared
criteria and external observer follow As You Were. These are Nine Lives tests.

* Disposable Linux KVM only. With no marker, stop a monitor for over 3 s,
  require a client timeout and no change of owner. Resume and require progress.
* With the marker present before launch, send SIGSTOP to 100 successive owners
  during writes. Require 100 replacements, same boot and connected stream,
  advancing sequence, intact disk and no request replay. Count detection time
  in end-to-end gaps. The post-death standstill alone cannot measure this.
* In a points build require all 26 distinct locations to fire, recording misses
  separately. Require the original guest and per-CPU read/write oracle to
  survive with zero discrepancies. Also park just one exit handler, leaving
  the pulse thread alive. Pre-ownership hangs use the existing handover
  deadline, since only the old keeper may revoke the offer.
* Under sustained storage load and intentional guest pause require no
  replacement. Resume and check guest progress. Preserve failed runs.
* Negative tests must reject missing, repeated or unsuccessful trials.
  Passing samples cannot rule out every scheduling or hardware stall.

## Operator notes

The watchdog is in the released monitor since v0.5.0 and off unless a server asks for it.

Use a disposable KVM machine. Build with `tools/build test`. Create
`/run/virtax/nine-lives.watch` as root **before** installing the new monitor
with `sudo ./ninelives install out/virtax-vmm`. Confirm a `virtax-pulse`
thread under the guest monitor's /proc/PID/task directory. Remove the marker
and replace the monitor to disable it. Each fresh executable samples the
marker at startup, including spare monitors and successors. It is host-wide.

The keeper samples about every 100 ms. After 1.5 seconds without a pulse
or with an identical pending exit or journal token, it rechecks ownership
and targets the owner through its pidfd. Linux must confirm death before the
keeper uses the old memory. A candidate still waiting to claim the guest
uses the older 15-second deadline. A slow successor can therefore take
much longer than a stopped owner.

Idle CPUs have no outstanding exit. Storage connection, wait and reset
paths suppress worker alarms while allowing pulse supervision. This can
hide another worker's stall. Published pauses suppress both alarms,
including the paused state during save. A sampling gap over 500 ms resets
the observation period. This cannot distinguish all CPU starvation from
deadlock, unblock an uninterruptible kernel wait or detect a stalled thread
outside the tracked paths. Do not enable on production hosts based on one
campaign.

To repeat, use the four watchdog jobs in [prove](.github/workflows/prove.yml).
The points build deliberately injects failures. Never install it on a shared
host. The disabled control and the 100-freeze campaign use the normal build.
