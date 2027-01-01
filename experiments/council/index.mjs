// Only Actions injects the run-scoped artifact client credentials.
import {spawnSync} from 'node:child_process'
const result = spawnSync('bash', ['-ec', '. ~/virtax/env; sudo setfacl -m "u:$(id -un):rw" /dev/kvm; exec python3 -m experiments.council.run'], {stdio:'inherit'})
process.exitCode = result.status ?? 1
