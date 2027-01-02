# Lose a server under a running machine

What it is, what it showed and what it does not do: [docs/lost-server.md](../../docs/lost-server.md).

| File | What it does |
| --- | --- |
| [`machine.sh`](machine.sh) | Makes a network, a disk from `python:3.13-alpine`, and a machine with the label `standby=true` |
| [`account.py`](account.py) | The program in the machine: counts and hashes each question, writes it to a synced file and to SQLite, then answers |
| [`asker.py`](asker.py) | The client: one TCP connection, never opened again. Each answer must be the next number |
| [`lost-server`](lost-server) | One turn per word: has the other server stand by, starts the client, loses a server, waits until it is back, and checks all of it |
| [`verify.py`](verify.py) | In the machine, after the lost server is back: reads file and database from the disk with the page cache dropped |
| [`released.py`](released.py) | The same with the files of a release and three workers: a machine with 4 processors and 4 GiB and one with PostgreSQL 17 lose their server together, again and again, and only `ninelives guard` sees to the next one. It also measures what standing by costs |
| [`summary.py`](summary.py) | The tables of the page, from the lines that `lost-server` wrote |

## What it needs

Three servers with Linux 7.0 and KVM, in one network. **It resets them: use servers that have nothing else on them.**

- **c** has virtax's control node, ingress and object storage, and runs these files. It reaches the other two by `ssh a` and `ssh b`, with `sudo` and no password.
- **a** and **b** are workers of those names, with `virtax-worker` and `virtax-vmm` built from [the branch `nine-lives-twin`](https://github.com/LSUDOKO/virtax/tree/nine-lives-twin): `cargo build --release -p virtax-worker -p virtax-vmm`. The services have to start by themselves after a reset.
- `~/lab.env` on c exports what `vx` needs to reach the control node.

## Run it

```sh
./machine.sh twin a --label standby=true
./lost-server reset panic cut worker restart standby --machine twin --out out/mine.jsonl
./summary.py out/mine.jsonl
```

A turn takes about a minute and a half, most of it the lost server's own start. The same by hand:

```sh
vx machine create ... --label standby=true
vx machine move MACHINE --to b      # b stands by, for as long as this move lasts
```
