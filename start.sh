#!/bin/bash
set -eu
cd "$HOME/rbd"
if pgrep -f 'python.*[ /]bot[.]py' >/dev/null; then
  echo "Stop Puzzle Bot first"
  exit 1
fi
if ! curl -fsS http://127.0.0.1:8008/_matrix/client/versions >/dev/null; then
  (cd ../puzzle/data/synapse && ../../env/bin/python -m synapse.app.homeserver -c homeserver.yaml --daemonize)
  for i in {1..60}; do
    curl -fsS http://127.0.0.1:8008/_matrix/client/versions >/dev/null && break
    sleep 1
  done
fi
curl -fsS http://127.0.0.1:8008/_matrix/client/versions >/dev/null
umask 077
if ! pgrep -x mautrix-signal >/dev/null; then
  (cd ../puzzle/data/signal; nohup ./mautrix-signal >> "$HOME/rbd/bridge.log" 2>&1 </dev/null &)
fi
nohup flock -n relay.lock "$HOME/app/venv/bin/python" relay.py >> relay.log 2>&1 </dev/null &
