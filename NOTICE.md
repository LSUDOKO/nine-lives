# Licence

Patch 0001 changes virtax's shared program helpers, which are under Apache-2.0, and is under the
same. The other patches in `patches/` change virtax's monitor, worker, storage server and
cluster log, which are its core, and are under virtax's own licence for that part, the PolyForm Noncommercial License 1.0.0 with the Virtax Small Company Exception:
<https://github.com/boxd-sh/virtax/blob/v0.1.30/LICENSE>.

Required Notice: Copyright (c) 2026 Azin Tech Operating Company B.V.

virtax is fetched from its own repository when the programs are built; none of its source is here
besides the lines a patch shows around a change.

The kernel module in `kernel/` is under GPL-2.0, as its files say. It is a program of its own: the
monitor asks it through a device.
