"""Read new mautrix-signal messages locally. Never send a Signal reply."""
import base64
import hashlib
import io
import json
import re
import sqlite3
import time
from pathlib import Path
from urllib.parse import quote

import requests
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from PIL import Image, ImageOps

ROOT = Path.home() / "puzzle"
SITE = "https://rbd-art.kyle4068.workers.dev"
MATRIX = "http://127.0.0.1:8008/_matrix/client"
MAX_MEDIA = 10 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 25_000_000

# Use the bridge's authenticated Signal mapping, never a display name.
QUERY = """
SELECT m.rowid,p.mxid,m.mxid,m.sender_mxid
FROM message m JOIN portal p
 ON m.room_id=p.id AND m.room_receiver=p.receiver AND m.bridge_id=p.bridge_id
JOIN user_login u ON u.id=p.receiver AND u.bridge_id=p.bridge_id
WHERE m.rowid>? AND m.timestamp>=? AND p.room_type='dm'
 AND p.mxid IS NOT NULL AND m.sender_id=p.id AND m.edit_count=0
ORDER BY m.rowid LIMIT 100
"""


def media_path(event, sender):
    c = event.get("content", {})
    body = c.get("body", "")
    if (event.get("type") != "m.room.message" or event.get("sender") != sender
            or c.get("msgtype") != "m.image" or not isinstance(body, str)
            or not re.match(r"^/diddley(?:\s|$)", body)
            or c.get("filename") == body or "m.relates_to" in c):
        return None
    match = re.fullmatch(r"mxc://puzzle\.local/([\w-]+)", c.get("url") or "")
    if match:
        return "/v1/media/download/puzzle.local/" + match[1]


def normalize(raw):
    # Adapted from Slyf-board relay.normalize. Strip metadata and fit a D1 row.
    with Image.open(io.BytesIO(raw)) as image:
        if image.width * image.height > Image.MAX_IMAGE_PIXELS:
            return None
        image = ImageOps.exif_transpose(image).convert("RGB")
        image.info.clear()
        for size in (2200, 1600, 1100):
            image.thumbnail((size, size))
            output = io.BytesIO()
            image.save(output, format="WEBP", quality=85)
            if output.tell() <= 1800000:
                return output.getvalue()


def publish(key, identity, photo):
    meta = dict(id=hashlib.sha256(identity.encode()).hexdigest(),
                time=time.time_ns() // 1000000, caption="")
    payload = json.dumps(meta).encode() + b"\n" + photo
    sig = base64.b64encode(key.sign(payload)).decode()
    response = requests.post(SITE + "/publish", data=payload, timeout=40,
                             allow_redirects=False, headers={"X-Signature": sig})
    if response.status_code != 204:
        raise RuntimeError("Upload failed")


def process(client, key, room, event_id, sender):
    path = "/v3/rooms/" + quote(room, safe="") + "/event/" + quote(event_id, safe="")
    response = client.get(MATRIX + path, timeout=10)
    if response.status_code == 403:
        # Join only a DM mapped to this login by the local Signal bridge.
        client.post(MATRIX + "/v3/join/" + quote(room, safe=""), json={}, timeout=10).raise_for_status()
        response = client.get(MATRIX + path, timeout=10)
    response.raise_for_status()
    media = media_path(response.json(), sender)
    if not media:
        return
    with client.get(MATRIX + media, stream=True, timeout=20, allow_redirects=False) as result:
        result.raise_for_status()
        raw = result.raw.read(MAX_MEDIA + 1)
    if len(raw) <= MAX_MEDIA:
        photo = normalize(raw)
        if photo:
            publish(key, room + "\0" + event_id, photo)
            print("Published image", flush=True)


def main():
    key = load_pem_private_key(Path("key").read_bytes(), password=None)
    client = requests.Session()
    client.trust_env = False
    client.headers["Authorization"] = "Bearer " + (ROOT / "token").read_text().strip()
    db = sqlite3.connect((ROOT / "data/signal/signal.db").as_uri() + "?mode=ro", uri=True)
    start = time.time_ns()
    cursor = 0
    print("RBD listening", flush=True)
    while True:
        for row, *args in db.execute(QUERY, (cursor, start)).fetchall():
            for attempt in range(3):
                try:
                    process(client, key, *args)
                    break
                except Exception as exc:
                    print("Delivery error", type(exc).__name__, flush=True)
                    time.sleep(2 ** attempt)
            cursor = row
        time.sleep(2)


if __name__ == "__main__":
    main()
