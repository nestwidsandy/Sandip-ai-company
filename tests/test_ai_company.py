import os
import unittest
import io
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from scripts.ai_company import PAGE_MAP, prompts_for_run
from datetime import datetime, timezone


class AiCompanyTests(unittest.TestCase):
    def test_required_output_paths_exist_in_page_map(self):
        expected = {
            "output/sachhi-kahaniyan",
            "output/story-with-priyanka",
            "output/real-estate/nestwidsandy",
            "output/google/nestwidsandy",
            "output/real-estate/supreme-properties",
            "output/linkedin",
            "output/comments",
            "output/groups",
        }
        self.assertEqual(expected, {directory for _, directory in PAGE_MAP.values()})

    def test_prompts_cover_required_safety_and_format_rules(self):
        prompts = prompts_for_run(datetime(2026, 12, 24, tzinfo=timezone.utc))
        self.assertIn("third person only", prompts["sachhi-kahaniyan"])
        self.assertIn("exactly 30 hashtags", prompts["sachhi-kahaniyan"])
        self.assertIn("do not use main or maine", prompts["sachhi-kahaniyan"])
        self.assertIn("doctor-advice", prompts["story-with-priyanka"])
        self.assertIn("vashikaran", prompts["story-with-priyanka"])
        self.assertIn("Rs. 399", prompts["facebook-groups"])
        self.assertIn("2 approved posts per day", prompts["facebook-groups"])

    def test_workflow_has_permanent_cron_and_no_530_post(self):
        workflow = Path(".github/workflows/ai-company.yml").read_text(encoding="utf-8")
        self.assertIn('30 0,3,6,9,12,15,18,21 * * *', workflow)
        self.assertNotIn("5:30", workflow)

    def test_missing_api_key_returns_no_live_claim(self):
        with patch.dict(os.environ, {}, clear=True):
            import scripts.ai_company as module
            output = io.StringIO()
            with redirect_stdout(output):
                status = module.main()
        self.assertEqual(status, 0)
        output_text = output.getvalue()
        self.assertIn("GEMINI_API_KEY", output_text)


if __name__ == "__main__":
    unittest.main()
