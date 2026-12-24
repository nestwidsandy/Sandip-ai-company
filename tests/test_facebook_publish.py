import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts.facebook_publish import publish


class FacebookPublishTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        root = Path(self.temp_dir.name)
        self.image = root / "poster.png"
        self.image.write_bytes(b"png test data")
        self.caption = root / "caption.txt"
        self.caption.write_text("Merry Christmas", encoding="utf-8")

    def test_missing_page_secret_skips_without_request(self):
        with patch.dict(os.environ, {"SUPREME_FB_PAGE_ID": "page-id"}, clear=True):
            output = io.StringIO()
            with redirect_stdout(output), patch("scripts.facebook_publish.urlopen") as post:
                status = publish("supreme-properties", self.image, self.caption)
        self.assertEqual(status, "missing-secrets")
        self.assertIn("SUPREME_FB_PAGE_TOKEN", output.getvalue())
        post.assert_not_called()

    def test_photo_post_returns_and_persists_post_id(self):
        marker = Path(self.temp_dir.name) / "facebook-post-id.txt"
        payload = json.dumps({"id": "photo-id", "post_id": "page_post-id"}).encode()
        response = io.BytesIO(payload)
        with patch.dict(
            os.environ,
            {
                "SUPREME_FB_PAGE_ID": "page-id",
                "SUPREME_FB_PAGE_TOKEN": "private-token",
            },
            clear=True,
        ), patch("scripts.facebook_publish.urlopen", return_value=response) as post:
            output = io.StringIO()
            with redirect_stdout(output):
                result = publish(
                    "supreme-properties",
                    self.image,
                    self.caption,
                    marker,
                )
        self.assertEqual(result, "page_post-id")
        self.assertEqual(marker.read_text(encoding="utf-8"), "page_post-id\n")
        self.assertIn("PUBLISHED: page_post-id", output.getvalue())
        self.assertNotIn("private-token", output.getvalue())
        request = post.call_args.args[0]
        self.assertIn(b"private-token", request.data)
        self.assertIn(b"Merry Christmas", request.data)

    def test_existing_once_marker_prevents_duplicate_post(self):
        marker = Path(self.temp_dir.name) / "facebook-post-id.txt"
        marker.write_text("already-posted\n", encoding="utf-8")
        output = io.StringIO()
        with redirect_stdout(output), patch("scripts.facebook_publish.urlopen") as post:
            result = publish(
                "supreme-properties",
                self.image,
                self.caption,
                marker,
            )
        self.assertEqual(result, "already-published")
        post.assert_not_called()

    def test_unapproved_poster_skips_without_request(self):
        output = io.StringIO()
        with patch.dict(
            os.environ,
            {
                "SUPREME_FB_PAGE_ID": "page-id",
                "SUPREME_FB_PAGE_TOKEN": "private-token",
            },
            clear=True,
        ), redirect_stdout(output):
            with patch("scripts.facebook_publish.urlopen") as post:
                status = publish(
                    "supreme-properties",
                    self.image,
                    self.caption,
                    require_premium_approval=True,
                )
        self.assertEqual(status, "poster-not-approved")
        self.assertIn("nothing was published", output.getvalue())
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
