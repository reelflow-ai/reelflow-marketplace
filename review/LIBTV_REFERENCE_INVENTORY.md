# LibTV 参考内容清单

这份清单用于 Prompt 架构师审阅。LibTV 原始参考文件保存在本地目录：

```text
references/libtv-marketplace-reference/
```

该目录已加入 `.gitignore`，不会进入 ReelFlow 公开仓库。

## 参考项目结构

```text
plugins/libtv/
├── .codex-plugin/plugin.json
├── .mcp.json
├── assets/libtv-icon.svg
└── skills/
```

## 参考配置

### MCP 配置

```text
plugins/libtv/.mcp.json
```

作用是配置 LibTV Remote MCP 地址和工具超时时间。

### Plugin 元数据

```text
plugins/libtv/.codex-plugin/plugin.json
```

包含插件名称、版本、作者、Skill 目录、MCP 配置、UI 展示信息和默认提示词。

### Marketplace 元数据

```text
marketplace.json
```

描述 Marketplace 名称、插件来源、安装策略和认证时机。

## LibTV Skill 能力

### `libtv-use`

通用创作路由。重点能力包括：

- 项目和画布定位
- 模型发现和实时输入契约
- 图片、视频和音频生成路由
- 参考素材绑定
- 任务状态和结果核验
- 角色、声音、资产、剧本、分镜和时间线管理
- 失败恢复和幂等提交
- 导出和交付检查

### `libtv-to-treatment`

画布成果到导演提案的工作流。重点能力包括：

- 读取完整项目资产
- 区分图片、视频、音频、剧本和分镜
- 维护资产来源和版本
- 选择素材并组织导演观点
- 生成 16:9 可翻页 Treatment
- 记录访问证据和缺失项

### `libtv-blender-live-action`

剧本到白模预演再到实拍化视频的制作流程。重点能力包括：

- 场景空间分析
- 场景多视角连续性
- 角色三视图和身份锁定
- Blender 空间和摄影机调度
- 人物走位和镜头节拍
- 参考素材连接
- 最终视频核验

### `music-driven-product-ad`

配乐驱动的一镜到底产品广告流程。重点能力包括：

- 产品和主角锁定
- 音乐节奏和视觉事件映射
- 固定侧视剖面空间
- 右向运动和连续空间切换
- 产品落点、动作高潮和结尾停顿
- 音画核验和成片交付

## 可迁移方法

适合迁移到 ReelFlow 的部分：

- 创作意图优先
- 剧本节拍拆解
- 参考素材角色分配
- 角色、服装、产品和场景连续性
- 摄影机运动和人物调度
- 物理动作和可见终点
- 光源、材质和环境声的具体化
- 反空泛提示词检查
- 生成前检查和生成后证据分层

依赖 LibTV 专用能力的部分：

- Script V2 分镜表
- LibTV 时间线编辑
- LibTV 角色、资产和声音库
- Blender 画布联动
- LibTV Agent 会话
- Zen Piano 录音和音频交付
- LibTV 专用导出和交付接口
