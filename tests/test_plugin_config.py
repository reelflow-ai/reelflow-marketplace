import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MCP_CONFIG = ROOT / "plugins" / "reelflow-test" / ".mcp.json"
PLUGIN_MANIFEST = ROOT / "plugins" / "reelflow-test" / ".codex-plugin" / "plugin.json"


class PluginConfigurationTests(unittest.TestCase):
    def test_mcp_config_contains_public_oauth_client_and_read_only_scopes(self):
        config = json.loads(MCP_CONFIG.read_text())
        server = config["mcpServers"]["reelflow-test"]

        self.assertEqual(server["type"], "http")
        self.assertEqual(server["url"], "https://mcp-test.reelflow.ai/mcp")
        self.assertEqual(server["oauth"], {
            "client_id": "reelflow-codex-test",
            "callback_url": "http://127.0.0.1/callback",
        })
        self.assertEqual(
            server["scopes"],
            [
                "account:read",
                "model:read",
                "project:read",
                "canvas:read",
                "generation:read",
            ],
        )

    def test_mcp_config_does_not_contain_credentials_or_write_scopes(self):
        raw = MCP_CONFIG.read_text().lower()
        for forbidden in ("client_secret", "access_token", "refresh_token", "password"):
            self.assertNotIn(forbidden, raw)

        config = json.loads(MCP_CONFIG.read_text())
        scopes = config["mcpServers"]["reelflow-test"]["scopes"]
        self.assertFalse(any(scope.endswith(":write") for scope in scopes))
        self.assertNotIn("generation:quote", scopes)
        self.assertNotIn("generation:run", scopes)

    def test_plugin_version_is_bumped(self):
        manifest = json.loads(PLUGIN_MANIFEST.read_text())
        self.assertEqual(manifest["version"], "0.4.1")


if __name__ == "__main__":
    unittest.main()
