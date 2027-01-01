# What happens when the other server stops answering?

Nine Lives normally keeps the original guest on the same Linux kernel. Three experiments ask how far an application can go if its client has another way to get an answer. All use disposable Virtax 0.1.30 installations with KVM.

| Path | What the client can rely on | What must stay up |
|---|---|---|
| Live transaction replica | One ordered history through a missing commit reply | A single gateway, its journal and a second database |
| Binary stream | One TCP connection to a gateway while a backend disappears | The gateway and a deterministic replica with the same byte stream |
| Redundant reads | The first valid response for a scheduled read | At least one current copy of the data. This benchmark also drains both copies for verification |

## A transaction at the instant of failure

[The lab](../experiments/duplex.py) starts two concurrent GitHub jobs. Each creates its own Virtax installation and SQLite guest. A client TCP socket and a single [output gate](../experiments/gate.py) live on the destination runner. There is no shared VM disk. The runners exchange synthetic JSON through immutable workflow artifacts because they have no direct inbound connection.

1. The gateway records the request locally. It sends the next numbered command to the destination guest, which commits with synchronous writes before returning the entire ledger.
2. The primary receives that command through the lab transport. Normally the two responses must agree byte for byte. Disagreement stops the session.
3. The source privately chooses a request from four through six. After committing that request and before publishing its reply, it kills the processes of the Virtax service groups on its disposable runner. The harness checks that the KVM monitor was among them and that the original processes exited.
4. The destination learns nothing from the source harness about the chosen request. When the matching artifact fails to arrive within the poll deadline, the gate commits epoch two and the saved answer together before sending the answer to the client. Further requests go to the surviving guest alone. No clean shutdown or promotion message is required.

[Run one](https://github.com/LSUDOKO/nine-lives/actions/runs/53183794436) and [the independent repeat](https://github.com/LSUDOKO/nine-lives/actions/runs/53184552436) record each side separately. The final check compares every client prefix with the source's last commit and checks the exact transition to epoch two.

Both random draws happened to withhold the fifth response. Each client received all nine answers in order. The fifth request took 27.053 s and 28.218 s respectively. These two trials do not cover every cut position.

### Failure boundary

A timeout cannot distinguish a dead server from a partition. The gate excludes late replies by never asking the old primary for another result. It is safe only when all effects pass through this single ingress and both backends are isolated from outside effects. It does not revoke disk ownership or power off a remote machine. A second gateway with its own journal would violate the assumption. A local file lock serializes users of the same journal. The frame interface is for a single serial caller. Unresolved frames block further service after a restart.

The old server's kernel and the GitHub runner agent survive to report the fault. The two boot IDs identify distinct OS instances. Physical placement is unknown. A power cut, transparent arbitrary VM continuation, a lost gateway, automatic rebuilding of the second copy and tolerance of a second server loss remain outside this demonstration. The 25-second polling deadline is for the CI transport. It measures neither network failover on a dedicated cluster nor a monitor pause.

## TCP without parsing application messages

[The byte gateway](../experiments/tcp_guard.py) accepts one connection, mirrors incoming bytes to two services and compares their output independent of TCP segmentation. A response from the primary alone is never forwarded. If the primary times out or disconnects, the gateway closes its primary socket and uses the replica's stream. On conflicting bytes it closes the session. Only services that durably commit before replying confer a durable acknowledgement.

To try it on a private test network with two isolated, deterministic services initialized with identical data, run one gateway per session. The client connects to localhost port 9000.

```sh
python3 -m experiments.tcp_guard --listen 127.0.0.1:9000 \
  --primary "$PRIMARY_IP:7000" --replica "$REPLICA_IP:7000" --timeout 1
```

The timeout is per primary socket operation. A shorter timeout trades redundancy for speed. The gateway sends every input twice. Never use it with independent external side effects. It does not handle independently randomized TLS handshakes, multiple writers, arbitrary session migration, discovery of an already-dead primary or loss of its own client socket.

[Four guests](../experiments/tcp_trial.py) run a client, ingress and two database services on one runner. Each request is eight bytes. Each answer is twelve bytes containing an order number and cumulative balance. The harness pins the original stock VMM by pidfd, waits for at least 30 commits and kills that monitor. It then compares all 300 client answers with the surviving guest's database.

The [first attempt](https://github.com/LSUDOKO/nine-lives/actions/runs/53184325860) returned all 300 answers but timed out before the final audit. The server retained its socket while waiting for inspection. The [next run](https://github.com/LSUDOKO/nine-lives/actions/runs/53184674855) closes the socket on EOF and uses a 45 ms primary timeout instead of 250 ms. Both records are retained. These are paced transactions on one connection, separate from the heavy read workload.

In the passing run the gate compared 408 bytes before excluding the primary, or 34 complete replies. The client received 3,600 bytes in all. The slowest response took 45.744 ms. This measures a client talking through a gateway in a different guest on the same KVM worker.

## Reads under pressure

[The observer](../benchmarks/mirror_client.py) sends every request over two persistent TCP streams, records the first checked answer online, then drains both streams before ending the window. Each backend checks its own 32,768 pages across 128 MiB. Each runs two CPU burners and a direct writer that synchronizes and reads back every block. All six counters must increase in every window. Every reply must carry the correct sequence, service identity, boot identity and page count. The observer runs on a separate VM on the same worker. Each trial alternates the interrupted server across 30 kills and 30 renewals of the installed build.

The benchmark checks availability of the same read operation on two independent working sets. It cannot establish consistency for mutable shared data. It requires two fully provisioned services and roughly doubles the backend work. A permanent failure would block the final verification drain. Delay starts at scheduled arrival, including client scheduling lag. The single-stream comparison uses the same requests under the same dual load.

[First pair](https://github.com/LSUDOKO/nine-lives/actions/runs/53184005374) · [Repeat pair](https://github.com/LSUDOKO/nine-lives/actions/runs/53184555620)

| Trial | Requests | Interrupted replies at least 100 ms | Worst interrupted (ms) | Worst first answer (ms) |
|---|---:|---:|---:|---:|
| First 1 | 4,196 | 1,045 | 462.928 | 53.435 |
| First 2 | 3,935 | 1,550 | 600.185 | 34.263 |
| Repeat 1 | 3,975 | 1,289 | 477.438 | 50.724 |
| Repeat 2 | 4,165 | 1,011 | 480.463 | 85.947 |

Across 240 transitions, none of the 16,271 first answers reached 100 ms. The uninterrupted peer alone also had zero misses. The advantage of racing here is that the observer does not need to predict which server is about to pause. The maximum observed delay is not a future guarantee.

## Reproduction

Run `python3 -m experiments.check_failover` to replay the [compressed records](../evidence/2027-01-01-failover). The TSV maps each run and original ZIP digest to its GitHub artifact. Run `python3 -m unittest discover -s tests` to exercise refusal paths and tampered evidence. Only dispatch the duplex, binary and mirror workflows on disposable GitHub-hosted runners. They create machines and deliberately terminate Virtax processes.

Run `model/check` to check [Output.tla](../model/Output.tla) and the earlier recovery model. TLC explores 508 distinct output states with six commands, one durable surviving replica, a unique gateway, possible partition, primary loss and delayed responses. Under weak fairness a pending command after primary loss eventually clears. Removing the durability guard violates SafeAck. Removing term checks violates Exclusive. These are expected negative controls. The model abstracts away payloads, disk faults, network timing and gateway failure.

[Keepsake](https://github.com/iftikar0016/keepsake) motivated checking externally visible answers against replicated state. [Astride](https://github.com/mohamedwael201193/astride) motivated testing beyond one running server. These experiments use independent guests and an external gateway. They do not distribute a single VM's processors or memory.

For recovery of a chosen but unpublished CPU and memory checkpoint, see [three-host voting and concurrent page updates](quorum.md).
