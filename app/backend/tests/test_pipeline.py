"""Standard-library tests for the PRD safety contract. Run with:

    python -m unittest discover -s tests -v
"""
from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing

_TEST_DB = os.path.join(tempfile.gettempdir(), "copilot_test_audit.db")
os.environ["AUDIT_DB_PATH"] = _TEST_DB
os.environ["USE_MOCK_LLM"] = "true"

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import settings  # noqa: E402
from services import audit, llm, pii, pipeline, retrieval  # noqa: E402


class CopilotPipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        audit.reset_demo_data()

    def test_pii_redacts_all_six_entity_classes(self) -> None:
        ticket = pipeline.get_ticket("1042")
        assert ticket is not None
        result = pii.redact(ticket.body)
        labels = {entity["type"] for entity in result.entities}
        expected = {"PERSON", "EMAIL", "PHONE", "POLICY_NUMBER", "ACCOUNT_NUMBER", "ADDRESS"}
        self.assertTrue(expected <= labels, f"missing {expected - labels}")
        for secret in ["john.smith@example.com", "+91-99999-99999",
                       "POL-2024-00123", "ACC-456789", "12 Main Street, Mumbai", "John Smith"]:
            self.assertNotIn(secret, result.redacted_text)
        self.assertTrue(all("*" in entity["masked"] for entity in result.entities))

    def test_retrieval_ranks_relevant_policy_and_sets_high_confidence(self) -> None:
        ticket = pipeline.get_ticket("1042")
        assert ticket is not None
        redacted = pii.redact(ticket.body)
        result = retrieval.retrieve(redacted.redacted_text)
        self.assertTrue(result.chunks)
        self.assertEqual(result.chunks[0].doc_id, "GOLD-HLT-V3")
        self.assertGreaterEqual(result.confidence, settings.confidence_threshold)

    def test_out_of_corpus_ticket_falls_back(self) -> None:
        ticket = pipeline.get_ticket("1047")
        assert ticket is not None
        redacted = pii.redact(ticket.body)
        result = retrieval.retrieve(redacted.redacted_text)
        self.assertLess(result.confidence, settings.confidence_threshold)
        suggestion = pipeline.generate_suggestion("1047")
        self.assertFalse(suggestion.available)
        self.assertTrue(suggestion.keywords)
        self.assertEqual(suggestion.reason, "confidence_below_threshold")

    def test_prompt_respects_token_budget(self) -> None:
        ticket = pipeline.get_ticket("1042")
        assert ticket is not None
        redacted = pii.redact(ticket.body)
        search = retrieval.retrieve(redacted.redacted_text)
        prompt = llm.build_messages(redacted.redacted_text, search.chunks)
        self.assertLessEqual(prompt.prompt_tokens, settings.max_tokens)
        self.assertLessEqual(len(prompt.included_chunks), settings.top_k)

    def test_approval_gate_rejects_unknown_actions(self) -> None:
        with self.assertRaises(ValueError):
            pipeline.record_action("1042", "A-17", "send-without-review")
        self.assertEqual(audit.total_events(), 0)

    def test_approval_gate_logs_action_and_marks_sent(self) -> None:
        suggestion = pipeline.generate_suggestion("1042")
        self.assertTrue(suggestion.available)
        result = pipeline.record_action("1042", "A-17", "approve")
        self.assertEqual(result["action"], "approve")
        self.assertEqual(result["status"], "SENT")
        actions = audit.events(event_type="agent_action")
        self.assertEqual(len(actions), 1)
        self.assertEqual(actions[0]["agent_id"], "A-17")
        self.assertEqual(actions[0]["final_response"], "SENT")

    def test_audit_log_is_append_only(self) -> None:
        audit.log_event(ticket_id="T-1", event_type="suggestion_generated", confidence=0.8)
        with closing(sqlite3.connect(_TEST_DB)) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE audit_events SET confidence = 0.1 WHERE ticket_id = 'T-1'")
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM audit_events WHERE ticket_id = 'T-1'")

    def test_no_raw_pii_reaches_audit_log(self) -> None:
        pipeline.generate_suggestion("1042")
        events = audit.events()
        blob = " ".join(str(value) for event in events for value in event.values())
        for secret in ["john.smith@example.com", "+91-99999-99999", "POL-2024-00123",
                       "ACC-456789", "John Smith"]:
            self.assertNotIn(secret, blob)

    def test_dashboard_metrics_are_computed(self) -> None:
        pipeline.generate_suggestion("1042")
        pipeline.record_action("1042", "A-17", "approve")
        pipeline.generate_suggestion("1047")
        from services import metrics

        data = metrics.compute_dashboard()
        self.assertEqual(data["suggestions_shown"], 2)
        self.assertEqual(data["override_rate"], 0.0)
        self.assertEqual(data["fallback_events"], 1)  # one low-confidence ticket
        self.assertGreater(data["fallback_rate"], 0.0)
        self.assertEqual(len(data["guardrails"]), 4)
        self.assertLessEqual(data["latency_p95_ms"], settings.latency_ceiling_s * 1000)
    def test_oversized_ticket_still_respects_token_budget(self) -> None:
        long_ticket = "policy coverage claim exclusion waiting period " * 400
        prompt = llm.build_messages(long_ticket, [])
        self.assertLessEqual(prompt.prompt_tokens, settings.max_tokens)
        self.assertIn("truncated", prompt.messages[1]["content"])

    def test_retrieval_does_not_mutate_shared_corpus(self) -> None:
        before = [chunk.score for chunk in retrieval.CHUNKS]
        retrieval.retrieve("policy cashless hospital claim")
        after = [chunk.score for chunk in retrieval.CHUNKS]
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main(verbosity=2)
