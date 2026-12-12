import json
from pathlib import Path
import stat
import tempfile
import unittest
from handoff import REQUIRED, save_new, verified_receipt

GOOD = ["0123456789abcdef" * 2, "default", "sha256:" + "a" * 64]

class HandoffTest(unittest.TestCase):
    def test_monitor_is_required_before_creating_progress(self):
        outcomes = dict.fromkeys(REQUIRED, True)
        outcomes.pop("nextmonitor")
        with self.assertRaises(ValueError):
            verified_receipt(*GOOD, outcomes)
        outcomes["nextmonitor"] = 1
        with self.assertRaises(ValueError):
            verified_receipt(*GOOD, outcomes)
        outcomes["nextmonitor"] = True
        r=verified_receipt(*GOOD,outcomes)
        self.assertEqual(r.remaining_stage,2)
        self.assertFalse(r.authorizes_installation)
        self.assertEqual(r.continuation,"/nextmonitor")

    def test_checkpoint_survives_writer_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            payload=verified_receipt(*GOOD,dict.fromkeys(REQUIRED,True))
            f=save_new(payload,temp)
            self.assertEqual(stat.S_IMODE(f.stat().st_mode),0o600)
            before=f.read_bytes()
            with self.assertRaises(FileExistsError):
                save_new(payload,temp)
            self.assertEqual(before,f.read_bytes())
            fields=set(json.loads(before))
            self.assertEqual(fields,{"schema","installation_id","profile","immutable_release_digest",
                                     "checkpoint","continuation","remaining_stage","authorizes_installation"})
            d=Path(temp)/"shared"
            d.mkdir(mode=0o755)
            with self.assertRaises(ValueError):
                save_new(payload,d)
