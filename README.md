# ReelFlow Marketplace

ReelFlow 的 Codex Plugin 目录。当前提供测试环境插件 `reelflow-test`。

## 当前环境

| 插件 | MCP 地址 | 版本 |
| --- | --- | --- |
| `reelflow-test` | `https://mcp-test.reelflow.ai/mcp` | `0.1.0` |

## 安装

```bash
codex plugin marketplace add https://github.com/reelflow-ai/reelflow-marketplace.git --ref main
codex plugin add reelflow-test@reelflow
```

安装后需要完成 ReelFlow OAuth 授权。当前插件只连接测试环境。

## 目录结构

```text
plugins/reelflow-test/
├── .codex-plugin/plugin.json
├── .mcp.json
├── assets/reelflow-icon.svg
└── skills/reelflow-use/SKILL.md
```

## 生产环境

生产插件应使用独立的 `reelflow` 名称，并将 MCP 地址切换为：

```text
https://mcp.reelflow.ai/mcp
```

生产发布前需要单独验证 OAuth 动态客户端注册、授权回调、刷新令牌和工具权限。
