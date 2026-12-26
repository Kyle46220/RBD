# RBD — Image Pile

https://rbd-art.kyle4068.workers.dev/

Send one photo with the exact caption `/diddley` in Signal Note to Self or in an incoming direct message to the linked number. Whitespace and additional text may follow the command. Use `/diddley /small`, `/diddley /medium` (default), or `/diddley /big`. Small and big scale the standard thumbnail dimensions by 0.65 and 1.5. Only the photo and size are published.

From the linked account, directly reply to the original image with `/delete` to remove it from D1 or `/small`, `/medium`, or `/big` to resize it. Commands in a conversation with someone else are visible to them. The relay hashes the Matrix room and original event ID, including for older photos. The original Signal message stays in the chat. Standalone commands are ignored.
 The command is shared access, not authentication. Anyone who knows it and the number can publish publicly. No replies are sent. Sending text separately, edits, groups and outgoing messages to others are ignored.

The private Signal bridge still receives personal messages and can store them on the pod. The publisher checks the local bridge mapping and Matrix event before fetching media. Only local image attachments up to 10 MiB and 25 megapixels are accepted. Images are re-encoded as static WebP without EXIF. A signed upload goes to the Worker. D1 holds the actual bytes. The public manifest lists the latest 52 URLs. The supplied Matter.js pile shows what fits on screen, polls every 30 seconds and uses its drawn fallback when empty. Popping removes a picture locally only. Previously cached copies may persist. New image responses use no-store.

## Existing puzzle-bot pod

The new code lives in ~/rbd. Keep the archived puzzle launcher disabled. The private Synapse, native mautrix-signal, token and SQLite state remain in ~/puzzle. This relay adapts Kyle46220/Slyf-board's Matrix media handling and normalization to the pod's existing bridge schema. The deployed pod uses ~/app/venv/bin/python.

Run in the InstaPods terminal after a reboot or manual stop:

    bash ~/rbd/start.sh
    tail ~/rbd/relay.log

To pause publishing and disconnect the bridge on this dedicated pod:

    pkill -TERM -f "^$HOME/app/venv/bin/python relay[.]py$"
    pkill -TERM -x mautrix-signal

New launches skip historical messages. The relay retries deliveries three times and logs error classes only. Re-send a missed photo after recovery. A long disconnection may require Signal relinking.

## Deployment

Copy relay.py, start.sh and test_relay.py to ~/rbd and install requirements.txt in the pod venv. Preserve ~/rbd/key (Ed25519, mode 0600). For a fresh install only, generate with openssl genpkey -algorithm ed25519 -out key under umask 077 and update PUBLIC_KEY in wrangler.jsonc with the base64 raw public key. Never commit the private key. Run tests in ~/rbd with ~/app/venv/bin/python -m unittest.

For databases created before size support, run upgrade.sql once before deploying. Production has already been upgraded. For a fresh installation run

    npx wrangler d1 execute rbd-art --remote --file schema.sql
    npx wrangler deploy

The Worker uses the D1 binding and public verification key in wrangler.jsonc. No Signal credentials are needed in Cloudflare.

### Updating the design

Edit index.html in this repository and deploy with Wrangler. The Cloudflare dashboard editor replaces the entire Worker, including Signal commands and D1 logic. If using that editor, generate a current complete module with `python bundle.py > /tmp/rbd-worker.mjs` and preserve the DB and PUBLIC_KEY bindings. Old copies of the module can silently disable resizing. Check that /art URLs end with ?size=small, ?size=medium or ?size=big after deployment.
