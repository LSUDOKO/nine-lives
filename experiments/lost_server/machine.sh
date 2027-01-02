# On c: machine.sh NAME WORKER [--label standby=true]: a network, a disk from an image and a machine that keeps accounts.
set -euo pipefail; . ~/lab.env; cd "$(dirname "$0")"
name=$1 on=$2; shift 2
id() { python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])'; }
[ -s net ] || vx network create --name lab --json | id > net
[ -s boot ] || { vx disk from-image docker.io/library/python:3.13-alpine --name lab --json | id > boot; vx disk wait "$(cat boot)" > /dev/null; }
disk=$(vx disk copy "$(cat boot)" --name "$name" --json | id); vx disk wait "$disk" > /dev/null
vx machine create "$disk" --name "$name" --on "$on" --cpus 1 --memory 256M --net eth0="$(cat net)" "$@" --wait --json -- python3 -c "$(cat account.py)" 32 | id > "$name.id"
vx machine get "$(cat "$name.id")"
