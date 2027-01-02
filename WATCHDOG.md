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
