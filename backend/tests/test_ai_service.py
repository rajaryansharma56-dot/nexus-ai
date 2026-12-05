import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.services.ai_service import (
    generate_ai_response,
    NEXUS_SYSTEM_PROMPT,
)


class TestAIService(unittest.TestCase):

    @patch("app.services.ai_service.Groq")
    def test_limits_history_to_latest_20_messages(self, mock_groq):
        messages = [
            {"role": "user", "content": f"Message {i}"}
            for i in range(25)
        ]

        mock_groq.return_value.chat.completions.create.return_value = (
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="AI response")
                    )
                ]
            )
        )

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            result = generate_ai_response(messages)

        self.assertEqual(result, "AI response")

        sent_messages = (
            mock_groq.return_value.chat.completions.create.call_args.kwargs[
                "messages"
            ]
        )

        self.assertEqual(len(sent_messages), 21)
        self.assertEqual(sent_messages[0]["content"], NEXUS_SYSTEM_PROMPT)
        self.assertEqual(sent_messages[-1]["content"], "Message 24")
        self.assertEqual(sent_messages[1]["content"], "Message 5")

    @patch("app.services.ai_service.Groq")
    def test_includes_organization_context(self, mock_groq):
        mock_groq.return_value.chat.completions.create.return_value = (
            SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="Workspace response")
                    )
                ]
            )
        )

        context = {
            "organization_name": "TechNova Solutions",
            "user_role": "owner",
        }

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            result = generate_ai_response(
                [{"role": "user", "content": "Hello"}],
                context,
            )

        sent_messages = (
            mock_groq.return_value.chat.completions.create.call_args.kwargs[
                "messages"
            ]
        )

        self.assertEqual(result, "Workspace response")
        self.assertIn("TechNova Solutions", sent_messages[1]["content"])
        self.assertIn("owner", sent_messages[1]["content"])

    def test_raises_error_without_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(
                ValueError,
                "Groq API key is not configured",
            ):
                generate_ai_response([])


if __name__ == "__main__":
    unittest.main()
