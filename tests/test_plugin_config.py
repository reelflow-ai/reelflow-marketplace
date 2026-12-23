import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MCP_CONFIG = ROOT / "plugins" / "reelflow" / ".mcp.json"
PLUGIN_MANIFEST = ROOT / "plugins" / "reelflow" / ".codex-plugin" / "plugin.json"


class PluginConfigurationTests(unittest.TestCase):
    def test_mcp_config_contains_public_oauth_client_and_read_only_scopes(self):
        config = json.loads(MCP_CONFIG.read_text())
        self.assertEqual(set(config), {"mcpServers"})
        self.assertEqual(set(config["mcpServers"]), {"reelflow"})
        server = config["mcpServers"]["reelflow"]

        self.assertEqual(set(server), {"type", "url", "tool_timeout_sec", "scopes", "oauth"})
        self.assertEqual(server["tool_timeout_sec"], 1200)
        self.assertEqual(server["type"], "http")
        self.assertEqual(server["url"], "https://mcp.reelflow.ai/mcp")
        self.assertEqual(server["oauth"], {
            "client_id": "reelflow-codex-prod",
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
        scopes = config["mcpServers"]["reelflow"]["scopes"]
        self.assertFalse(any(scope.endswith(":write") for scope in scopes))
        self.assertNotIn("generation:quote", scopes)
        self.assertNotIn("generation:run", scopes)

    def test_production_manifest(self):
        manifest = json.loads(PLUGIN_MANIFEST.read_text())
        self.assertEqual(manifest["name"], "reelflow")
        self.assertEqual(manifest["mcpServers"], "./.mcp.json")
        self.assertNotIn("Write", manifest["interface"]["capabilities"])
        self.assertEqual(manifest["version"], "1.0.0")

    def test_public_marketplace_contains_only_production_plugin(self):
        marketplace = json.loads(
            (ROOT / ".agents" / "plugins" / "marketplace.json").read_text()
        )
        self.assertEqual([item["name"] for item in marketplace["plugins"]], ["reelflow"])
        self.assertEqual(marketplace["name"], "reelflow")
        plugin = marketplace["plugins"][0]
        self.assertEqual(plugin["source"], {"source": "local", "path": "./plugins/reelflow"})
        self.assertEqual(plugin["policy"]["authentication"], "ON_INSTALL")
        self.assertEqual([p.name for p in (ROOT / "plugins").iterdir() if p.is_dir()], ["reelflow"])

    def test_install_instructions_match_package(self):
        readme = (ROOT / "README.md").read_text()
        manifest = json.loads(PLUGIN_MANIFEST.read_text())
        self.assertIn(f"codex plugin marketplace add {manifest['repository']}.git --ref main", readme)
        self.assertIn("codex plugin add reelflow@reelflow", readme)
        self.assertIn(f"`{manifest['version']}`", readme)
        self.assertIn(json.loads(MCP_CONFIG.read_text())["mcpServers"]["reelflow"]["url"], readme)

    def test_public_files_use_production_identity(self):
        paths = [ROOT / "README.md"]
        for directory in ("plugins", ".agents", ".github", "tests", "review"):
            paths.extend((ROOT / directory).rglob("*"))
        for path in paths:
            if path.suffix not in {".md", ".json", ".py", ".yml", ".yaml", ".svg", ".toml"}:
                continue
            content = path.read_text(encoding="utf-8")
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertNotRegex(content, r"(?i)reelflow-(?:codex-)?(?:test|staging)\b")
                for host in re.findall(r"(?i)https?://([a-z0-9.-]*reelflow[.]ai)\b", content):
                    self.assertIn(host, {"reelflow.ai", "mcp.reelflow.ai"})


if __name__ == "__main__":
    unittest.main()
