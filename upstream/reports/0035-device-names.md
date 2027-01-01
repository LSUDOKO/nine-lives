# TypeScript SDK: a device given no name takes one that another device was given, so the machine is refused: name-twice

**virtax 0.1.26**, and `main` at 8b14ca6b, the newest as I write, where I ran the tests. The lines are of `main`. 0.1.24 and 0.1.25 have the same code.

### What happens

A device's `name` may be left out in `machine.device.net` and `machine.device.block`. When one device is named and another is not, both can go out under one name:

```ts
const { net } = client.machine.device;
await client.machine.create({
  from: image,
  devices: [net({ network: office, name: "net1" }), net({ network: storage })],
});
// sent as net1 and net1
```

The cluster takes no two devices of one name: `apply.rs` refuses it with NameTwice, "two devices of a machine have the same name". The caller gave one name, once, and is told of two.

It goes wrong the other way round too: `[net({ network }), net({ network, name: "net0" })]` is sent as net0 and net0.

I expected the device with no name to get one that is free. `addDevice`, `addNet` and `addBlock` do so for a machine that is there already: "the next free name of its kind".

### Why

`named` in `sdk/typescript/src/internal/machines.ts` (line 908) counts the devices of the same kind before this one and uses the number. It does not look at the names the others have. `#nextName`, which `addDevice` uses, does.

### What I ran, and what not

- A test that makes a machine with six lists of devices, against the SDK's own fake server, and looks at the names that were sent. On `main` four of the six have one name twice.
- The whole test suite of the SDK, and `bun run check`.

No real cluster was asked. That it refuses such a machine is by reading `cluster/src/apply.rs`, line 3717. I did not try a machine made from a point, whose own devices may have names too.

### As a terminal shows it

On `main` as it is, and with the mend below ([before](https://github.com/LSUDOKO/nine-lives/blob/bc793e5a8cb6db38f61ab6b6b4413e78798648dc/evidence/found/device-names-before.txt), [after](https://github.com/LSUDOKO/nine-lives/blob/bc793e5a8cb6db38f61ab6b6b4413e78798648dc/evidence/found/device-names-after.txt), as text).

<img src="https://raw.githubusercontent.com/LSUDOKO/nine-lives/bc793e5a8cb6db38f61ab6b6b4413e78798648dc/docs/media/found/found-device-names.png" width="100%" alt="four lists of devices on main are sent with one name twice, such as net1 and net1; with the mend the test passes">

With the mend, all 309 tests of the SDK pass.

### A mend that works here

[The patch, with the test](https://github.com/LSUDOKO/nine-lives/blob/bc793e5a8cb6db38f61ab6b6b4413e78798648dc/upstream/0035-A-device-given-no-name-at-a-machine-s-making-takes-n.patch), as `git am` takes it. `named` counts as before, and goes on to the next number while the name is one that another device has. So only lists that had one name twice are sent otherwise than today.
