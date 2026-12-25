import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import canva_poster


class CanvaPosterStatusTests(unittest.TestCase):
    def test_missing_secrets_report_pending_without_posting(self):
        with tempfile.TemporaryDirectory() as directory:
            status_path = Path(directory) / "canva-poster-status.json"
            with (
                patch.object(canva_poster, "STATUS_FILE", status_path),
                patch.dict(os.environ, {}, clear=True),
            ):
                self.assertEqual(canva_poster.main(), 0)
            report = json.loads(status_path.read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "pending")
        self.assertEqual(
            report["missing_secrets"],
            ["CANVA_ACCESS_TOKEN", "CANVA_BRAND_TEMPLATE_ID"],
        )
        self.assertFalse(report["poster_created"])
        self.assertFalse(report["live_posted"])


if __name__ == "__main__":
    unittest.main()
