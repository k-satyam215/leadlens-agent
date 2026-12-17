import os
import unittest
from unittest.mock import patch
import httpx
from providers import generate
from extract import Lead, supported, Person


class ProviderTests(unittest.TestCase):
    @patch.dict(os.environ, {"GROQ_API_KEY": "test"}, clear=True)
    @patch("providers.httpx.post")
    def test_fallback_does_not_forward_token(self, post):
        request = httpx.Request("POST", "https://example.org")
        result = Lead(
            overview="Developers build APIs. Teams test them.",
            target_audience="Engineers",
            emails=[],
            leadership=[],
            confidence=0.6,
        )
        post.side_effect = [
            httpx.Response(401, request=request),
            httpx.Response(
                200, request=request, json={"response": result.model_dump_json()}
            ),
        ]
        _, usage = generate("example", Lead)
        self.assertEqual(usage["provider"], "ollama")
        self.assertEqual(post.call_args.kwargs["headers"], {})

    def test_customer_exclusion(self):
        person = Person(name="Example Person", role="CEO", linkedin_url=None)
        self.assertFalse(
            supported(
                person, [{"url": "https://example.org/", "text": "Example Person, CEO"}]
            )
        )
