import unittest
from unittest.mock import patch
from crawl import clean, rank, crawl
from extract import Lead
from pydantic import ValidationError


class Tests(unittest.TestCase):
    def test_boundary(self):
        self.assertFalse(rank("https://example.com.evil.com/about", "example.com"))
        self.assertGreater(
            rank("https://www.example.com/about", "example.com"),
            rank("https://example.com/pricing", "example.com"),
        )

    def test_cleanup(self):
        data, _ = clean(
            '<nav>Menu</nav><script>fake@example.com</script><main>Hello world</main><footer><a href="mailto:hi@example.com">Email</a></footer>',
            "https://example.com",
        )
        self.assertEqual(data["text"], "Hello world")
        self.assertEqual(data["emails"], ["hi@example.com"])

    @patch("crawl.fetch", side_effect=ValueError("HTTP 404"))
    def test_bounded(self, fetch):
        pages, errors = crawl("example.com", None, 2)
        self.assertFalse(pages)
        self.assertEqual(len(errors), 4)

    def test_bounds(self):
        with self.assertRaises(ValidationError):
            Lead(
                overview="A company builds software. It tests code.",
                target_audience="Developers",
                emails=[],
                leadership=[],
                confidence=1.1,
            )
