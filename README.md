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

## 随包 Skills

| Skill | 用途 |
| --- | --- |
| `reelflow-use` | ReelFlow 项目、画布、节点、模型和报价操作 |
| `reelflow-storyboard` | 分镜拆解、镜头表、连续性和生成提示词 |
| `reelflow-camera-direction` | 摄影机运动、人物调度和空间连续性 |
| `reelflow-seedance-prompt` | Seedance 2.5 提示词、参考素材、动作、灯光和声音架构 |

分镜、摄影机和 Seedance Skill 参考了 LibTV 与 Seedance 2.5 的生产方法，并按 ReelFlow 当前工具能力重新编写。Skill 可以独立完成分镜和提示词设计。用户要求落画布时，再通过 ReelFlow MCP 交接到节点。LibTV 的结构化分镜表、时间线、Blender 和专用成片流程仍需要使用 LibTV Plugin 与 LibTV MCP。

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
