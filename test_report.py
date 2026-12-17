"""Offline checks for rendering untrusted page data."""
import unittest

from report import render


class ReportTests(unittest.TestCase):
    def test_failed_record_needs_no_model_fields(self):
        html = render({"domain": "unavailable.example", "status": "failed"})
        self.assertIn("Extraction failed", html)
        self.assertNotIn("confidence", html)

    def test_escape_content_and_keep_only_https_sources(self):
        html = render({
            "domain": "example.com",
            "status": "ok",
            "overview": "<script>alert(1)</script>",
            "target_audience": "R&D",
            "emails": [],
            "leadership": [],
            "confidence": 0.55,
            "sources": ["javascript:alert(1)", "https://example.com/about"],
            "usage": {"model": "test", "input_tokens": 10, "output_tokens": 4},
        })
        self.assertNotIn("<script>", html)
        self.assertNotIn("javascript:", html)
        self.assertIn('href="https://example.com/about"', html)
        self.assertIn("R&amp;D", html)
        self.assertIn("No verified names", html)
