import unittest
from relay import *


class RelayTests(unittest.TestCase):
    def test_caption(self):
        c = dict(msgtype="m.image", url="mxc://puzzle.local/abc", filename="photo.jpg")
        e = dict(type="m.room.message", sender="user", content=c)
        for body in ["/diddley", "/diddley Photo", "/diddley\nHello"]:
            c["body"] = body
            self.assertTrue(media_path(e, "user"))
            self.assertFalse(media_path(e, "someone"))
        for body in ["hi", "/diddleyx", " /diddley", "hi /diddley", "/DIDDLEY"]:
            c["body"] = body
            self.assertFalse(media_path(e, "user"))
        for field, value in [("msgtype", "m.text"), ("url", "https://example.org"),
                             ("m.relates_to", {}), ("filename", "/diddley")]:
            e["content"] = dict(c, body="/diddley", **{field:value})
            self.assertFalse(media_path(e, "user"))

    def test_mapping(self):
        db = sqlite3.connect(":memory:")
        db.executescript("""
        CREATE TABLE message(room_id,room_receiver,bridge_id,mxid,sender_mxid,timestamp,sender_id,edit_count,reply_to_id,id);
        CREATE TABLE portal(id,receiver,bridge_id,mxid,room_type);
        CREATE TABLE user_login(id,bridge_id);
        INSERT INTO user_login VALUES ('me',1);
        """)
        for contact, sender, kind, stamp in [
                ("me","me","dm",9), ("other","other","dm",9),
                ("other","me","dm",9), ("group","group","group",9), ("old","old","dm",1)]:
            if contact != "other" or sender != "me":
                db.execute("INSERT INTO portal VALUES (?,'me',1,'room',?)",(contact,kind))
            db.execute("INSERT INTO message VALUES (?,'me',1,'event','user',?,?,0,NULL,NULL)",(contact,stamp,sender))
        self.assertEqual([r[0] for r in db.execute(QUERY,(0,5))],[1,2])

    def test_strip(self):
        raw = io.BytesIO()
        Image.new("RGB",(10,10)).save(raw,"JPEG",exif=b"Exif\0\0private")
        photo = normalize(raw.getvalue())
        self.assertNotIn(b"private",photo)
        self.assertEqual(Image.open(io.BytesIO(photo)).format,"WEBP")

    def test_commands(self):
        self.assertEqual(thumbnail("/diddley"), "medium")
        for size in ("big","small","medium"):
            self.assertEqual(thumbnail("/diddley /"+size), size)
        c = {"msgtype":"m.text","body":"/delete"}
        e = {"type":"m.room.message","sender":"me","content":c}
        self.assertIsNone(management(e,"me",None))
        self.assertEqual(management(e,"me","photo"),("photo","delete"))
        c["m.relates_to"] = {"m.in_reply_to":{"event_id":"photo"}}
        for action in ("delete","big","medium","small"):
            c["body"] = "> <me> image\n\n/" + action
            self.assertEqual(management(e,"me",None),("photo",action))
        self.assertIsNone(management(e,"other",None))
        c["body"] = "/delete other"
        self.assertIsNone(management(e,"me",None))
