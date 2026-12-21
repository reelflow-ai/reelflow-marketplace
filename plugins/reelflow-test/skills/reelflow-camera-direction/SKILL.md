---
name: reelflow-camera-direction
description: Use when the user needs deliberate camera movement, blocking, spatial continuity, or performance direction for a ReelFlow image or video concept.
---

# ReelFlow 摄影机与表演调度

把剧本节拍转化为人物调度和摄影机行为。这个 Skill 负责创作规划，不假设 ReelFlow 已经提供 LibTV 的 Blender、时间线或成片导出能力。

## 调度顺序

1. 明确人物目标和当前场景的空间关系。
2. 标出动作、对白、反应、道具交互和信息揭示的节拍。
3. 决定观众在每个节拍需要看见的主体信息。
4. 为每个节拍选择景别、角度、焦点和摄影机运动。
5. 检查人物走位、视线方向、道具位置和光线方向能否连续。
6. 将结果写成镜头方案或生成提示词。

## 摄影机选择

- 推近用于逐步暴露情绪、细节或重要信息。
- 横移和跟拍用于保持人物与空间关系的可读性。
- 环绕用于展示关系变化或空间揭示，必须说明环绕的动机和结束角度。
- 摇摄用于把观众注意力从一个信息点转移到另一个信息点。
- 固定镜头用于等待表演、建立空间或强调停顿。
- 手持感只有在不稳定本身服务于情绪时使用，并说明幅度和节奏。

不要堆叠多个没有功能的运动。每个运动都应说明开始时机、目标主体和结束状态。

## 连续性检查

检查这些项目：

- 角色的左右关系和视线轴。
- 进出画面方向和动作起止位置。
- 服装、发型、产品外观和道具状态。
- 光线方向、色温、天气和时间。
- 场景入口、家具、墙面和背景标志物。
- 对白与嘴部表现、动作与声音的先后关系。

发现冲突时，优先调整镜头或走位，并保留用户原本的剧情意图。

## ReelFlow 适用边界

可以把调度结果用于 `create_node` 或 `update_node` 的生成提示词，但必须先读取当前工具 Schema。不要假设存在 `generate_video`、`task_status`、Blender 场景或时间线编辑工具。

如果用户需要 LibTV 的白模预演、结构化时间线或 Seedance 联动，切换到 LibTV 对应 Skill 和 MCP 连接完成。
