# ReelFlow Marketplace

ReelFlow 的 Codex Plugin 目录。当前提供测试环境插件 `reelflow-test`。

## 当前环境

| 插件 | MCP 地址 | 版本 |
| --- | --- | --- |
| `reelflow-test` | `https://mcp-test.reelflow.ai/mcp` | `0.4.1` |

## 安装

```bash
codex plugin marketplace add https://github.com/reelflow-ai/reelflow-marketplace.git --ref main
codex plugin add reelflow-test@reelflow
```

以上命令安装 GitHub 分支上已发布的内容。在线操作需完成 ReelFlow OAuth 授权。插件已内置测试环境的公共 OAuth 客户端和回环回调地址，用户无需手动填写客户端信息。默认只申请账号、模型、项目、画布和生成状态的读取权限。当前插件只连接测试环境。

## 随包 Skills

| Skill | 用途 |
| --- | --- |
| `reelflow-use` | ReelFlow 项目、画布、节点、模型和报价操作 |
| `reelflow-storyboard` | 分镜拆解、镜头表、连续性和生成提示词 |
| `reelflow-camera-direction` | 摄影机运动、人物调度和空间连续性 |
| `reelflow-seedance-prompt` | Seedance 2.5 提示词、参考素材、动作、灯光和声音架构 |

分镜、摄影机和 Seedance Skill 可离线完成创作。分镜用镜号与修订号关联计划、确认过的片段、提示词和节点结果。在线操作统一使用 `reelflow-use`。仅保存时核对节点后结束，询价和生成按用户请求分开处理。生成能力以当前服务提供的工具为准。第三方平台的时间线、白模或成片能力不会自动启用。

## 目录结构

```text
plugins/reelflow-test/
├── .codex-plugin/plugin.json
├── .mcp.json
├── assets/reelflow-icon.svg
└── skills/
    ├── reelflow-use/
    ├── reelflow-storyboard/
    ├── reelflow-camera-direction/
    └── reelflow-seedance-prompt/
```

每个 Skill 包含 `SKILL.md`、`agents/openai.yaml` 和按场景加载的参考说明。四个目录之间有相对链接，分发时请保留完整插件目录。

## 本地验收

可选的离线检查使用 Python 3.9 以上版本。安装开发依赖后，在仓库根目录运行以下命令。使用临时虚拟环境可避免改动系统 Python。

```bash
python3 -m venv /tmp/reelflow-check-env
/tmp/reelflow-check-env/bin/python -m pip install -r tests/requirements.txt
/tmp/reelflow-check-env/bin/python -B -m unittest discover -s tests -v
/tmp/reelflow-check-env/bin/python -B plugins/reelflow-test/skills/reelflow-storyboard/scripts/validate_sequence.py tests/fixtures/sequence.json
```

[样例记录](tests/fixtures/sequence.json)演示第二镜提前完成动作后，第三镜如何从实际终点继续。当前采用 [v2 交接格式](plugins/reelflow-test/skills/reelflow-storyboard/references/continuity.md)。旧数据需核实事件来源并补齐序列信息，不能直接作为已验收的 v2 数据。决策脚本现在输出 JSON 对象，原先比较字符串的调用方需改读 `action`。

[离线测试](tests/test_skills.py)和[模拟宿主测试](tests/test_gate.py)只在本地运行。CI 配置涵盖 Python 3.9 与 3.12。另有[六个前向试用样例](tests/fixtures/creative-review.json)，包含输入、选用 Skill、回复、模拟调用计划和复核意见。复测时只给模型输入，独立评估动作连续性、参考隔离、字数与工具范围，允许不同措辞。模拟调用计划不代表实际执行轨迹。

## 宿主集成与只读验收

[受控写入入口](plugins/reelflow-test/skills/reelflow-use/scripts/guarded_canvas.py)提供宿主调用的 Python API。其授权范围、接口映射和证据规则见[宿主接入](plugins/reelflow-test/skills/reelflow-use/references/host.md)。宿主须注入可信的适配器和授权，并封闭绕过入口的写通道。仅安装插件不会替换原始 MCP 服务或自动强制执行本地脚本。当前入口不提交付费任务。

本地 Codex CLI 已配置并授权 `reelflow-test` 时，可在 macOS 或 Linux 使用以下命令独立验证只读连接。它使用实验性 app-server 协议，只允许列模型、列项目、列首个项目的画布、读取首个画布摘要，不输出项目名称、标识或正文。缺少项目或画布时 `canvas_checked` 为 false。此命令不会在 CI 自动运行。

```bash
python3 -B tests/readonly_probe.py
```

在线保存回读、超时恢复、计费和实际成片质量需要在各自获授权的范围内另行验收。

## 生产环境

生产插件应使用独立的 `reelflow` 名称，并将 MCP 地址切换为：

```text
https://mcp.reelflow.ai/mcp
```

生产发布前需要单独验证 OAuth 动态客户端注册、授权回调、刷新令牌和工具权限。
