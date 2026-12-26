On an empty server, one command does all of it:

```
git clone https://github.com/LSUDOKO/nine-lives && cd nine-lives
./try
```

It installs virtax as a cluster of one if it is not there, installs the patched monitor, and starts a machine that counts. Then it kills that machine's monitor three times. After each kill it asks the machine how long it is up, which boot it is in, and how far it has counted.

The machine is left running, so that you can kill its monitor yourself.
