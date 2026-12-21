"""No game files or emulator required."""

from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock

from audit_stage_states import replay


class StateAudit(TestCase):
    def test_recognized_rejection(self):
        client = Mock()
        client.call.side_effect = RuntimeError("invalid snapshot history record")
        result = replay(client, Path("old.mcs"), b"", 0)
        self.assertEqual(result, {"status": "history rejected"})
        client.call.assert_called_once_with("load_state", {"path": "old.mcs"})

    def test_unrelated_failure_propagates(self):
        client = Mock()
        client.call.side_effect = RuntimeError("MCP EOF")
        with self.assertRaisesRegex(RuntimeError, "MCP EOF"):
            replay(client, Path("old.mcs"), b"", 0)
