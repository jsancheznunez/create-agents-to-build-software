#!/bin/sh
# Worker container entry point. It never migrates or seeds (only web does), and it needs the
# secrets file that web's bootstrap wrote to /data, so compose starts it after web is healthy.
# run_worker touches /tmp/worker.heartbeat, which the compose healthcheck reads.
set -eu

exec python -m incident_reporting run_worker
