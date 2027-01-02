# In the machine: is what is on its disk, not in its memory, whole? Every line is checked against the chain of hashes.
import hashlib, json, os, sqlite3, sys
os.sync(); open("/proc/sys/vm/drop_caches", "w").write("3")
lines = open("/var/account", "rb").read().split(b"\n")[:-1]
bad, count, chain, first = 0, 0, hashlib.sha256(), None
for at, line in enumerate(lines):
    part = line.split()
    good = len(part) == 3 and part[0] == b"%d" % (at + 1)
    if good:
        chain.update(part[1] + b"\n")
        good = chain.hexdigest().encode() == part[2]
    if not good:
        bad += 1
        first = first or [at + 1, line[:30].decode("latin1")]
try:
    base = sqlite3.connect("/var/account.db")
    sqlite = base.execute("PRAGMA integrity_check").fetchone()[0]
    rows = base.execute("SELECT count(*) FROM said").fetchone()[0]
except sqlite3.Error as error:
    sqlite, rows = repr(error), None
print(json.dumps(dict(lines=len(lines), bad=bad, first_bad=first, sqlite=sqlite, rows=rows)))
