// Only Actions injects the run-scoped artifact client credentials.
import {spawnSync} from 'node:child_process'
const result = spawnSync('bash', ['-ec', '. ~/virtax/env; exec python3 -m experiments.pg_pair'], {stdio:'inherit'})
process.exitCode = result.status ?? 1
