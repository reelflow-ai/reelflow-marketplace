# ReelFlow Marketplace

ReelFlow 的 Codex Plugin 目录。当前提供生产环境插件 `reelflow`。

## 当前环境

| 插件 | MCP 地址 | 版本 |
| --- | --- | --- |
| `reelflow` | `https://mcp.reelflow.ai/mcp` | `1.0.0` |

## 安装

```bash
codex plugin marketplace add https://github.com/reelflow-ai/reelflow-marketplace.git --ref main
codex plugin add reelflow@reelflow
```

首次安装时，第一条命令添加 ReelFlow Marketplace，第二条安装正式插件。随后在 Codex 中连接 ReelFlow，在浏览器登录并选择一个生产项目，核对权限后授权。若浏览器没有自动打开，从插件的连接入口发起授权。

回到 Codex，输入“查看我在 ReelFlow 中的项目”或“查询 ReelFlow 可用模型”。核对返回的项目是否与授权时选择的一致。需要验证画布时，输入“列出该项目的画布”。

插件默认申请五项只读权限，分别为 `account:read`、`model:read`、`project:read`、`canvas:read` 和 `generation:read`。实际可用范围由用户批准的权限和服务端共同决定。默认授权不包含写入、上传、报价或生成。工具列表中出现某个工具并不代表已有调用权限。

## 从旧连接迁移

1. 退出正在使用旧连接的会话。若有 `~/.codex/config.toml`，先在本机备份并妥善保管，不要上传配置或凭据。
2. 在 Codex 中断开旧连接，移除旧测试插件。检查配置中手动添加的 `[mcp_servers.reelflow]` 及其 OAuth 子表。若地址与上表不符，或同名配置会覆盖正式插件，只移除已确认的旧配置及其子表。保留其他 MCP Server 和无关设置，切勿覆盖整个文件。
3. 按上方命令安装正式插件，重新打开 Codex 并完成生产授权。旧连接不会自动迁移，勿复制旧令牌。
4. 确认只启用一个 ReelFlow 连接，核对生产地址、项目和其他 MCP Server 是否正常。

## 常见问题

- **出现 `invalid_grant` 或授权过期**　关闭重复会话，在 Codex 中断开该连接后重新授权。不要重复使用旧授权码、刷新令牌或浏览器回调链接。
- **旧插件或同名 Server 冲突**　按迁移步骤检查手动配置和已安装插件。若地址与上表不一致，停止授权并核对来源。
- **更新插件**　运行 `codex plugin marketplace upgrade reelflow` 刷新目录，在 Codex 中检查已安装版本。若仍为旧版，可运行 `codex plugin remove reelflow@reelflow` 后重新执行安装插件的命令。
- **权限不足**　核对当前项目与批准的读取权限。若漏选所需读取权限，重新授权。重新登录不会增加插件未申请的权限。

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
plugins/reelflow/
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

## 宿主集成

宿主按当前 MCP 服务实际返回的工具和权限执行操作。插件默认只申请读取权限。写入、上传、报价、生成和导出需要服务端提供对应工具、当前授权范围和用户明确请求。插件不会索取或保存用户 Token，也不会自动切换环境。
