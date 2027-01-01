// A slow lab transport for runners without inbound network access.
// Exchange only synthetic fixed-size frames, never commands or credentials.
import client, {ArtifactNotFoundError} from '@actions/artifact'
import {resolve} from 'node:path'
import {setTimeout as sleep} from 'node:timers/promises'
const [op, key, seconds] = process.argv.slice(2)
if (!/^(ready|ask|reply)-[0-9]+$/.test(key)) throw Error('bad key')
const name = 'lab-' + process.env.GITHUB_RUN_ATTEMPT + '-' + key
const dir = resolve('mail',key)
if (op === 'send') {
  await client.uploadArtifact(name,[resolve(dir,'state.bin')],dir,{retentionDays:1})
} else {
  const deadline = Date.now() + Number(seconds)*1000
  for (;;) {
    let record
    try { record = await client.getArtifact(name) }
    catch (err) {
      if (!(err instanceof ArtifactNotFoundError)) throw err
      if (Date.now() > deadline) process.exit(42)
      await sleep(1500)
      continue
    }
    if (record.artifact.size > 268435456) throw Error('oversized frame')
    await client.downloadArtifact(record.artifact.id,{path:dir})
    break
  }
}
