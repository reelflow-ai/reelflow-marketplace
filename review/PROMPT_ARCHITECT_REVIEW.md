# ReelFlow Prompt Skill 企业级评审包

## 评审目标

请评估 ReelFlow Plugin 中的两个 Skill 是否达到企业级提示词架构标准，并指出需要修改的规则、输出合同和边界。

## 当前 Skill 文件

```text
plugins/reelflow-test/skills/reelflow-storyboard/SKILL.md
plugins/reelflow-test/skills/reelflow-storyboard/agents/openai.yaml
plugins/reelflow-test/skills/reelflow-seedance-prompt/SKILL.md
plugins/reelflow-test/skills/reelflow-seedance-prompt/agents/openai.yaml
```

辅助 Skill：

```text
plugins/reelflow-test/skills/reelflow-use/SKILL.md
plugins/reelflow-test/skills/reelflow-camera-direction/SKILL.md
```

## 参考来源

LibTV 原始参考快照：

```text
references/libtv-marketplace-reference/plugins/libtv/skills/
```

Seedance 2.0 本地参考 Skill：

```text
/Users/zmdsql/.codex/skills/seedance-20/
```

本次适配只参考方法和工作流结构，未直接复制 LibTV 或 Seedance 的完整文本。

## 当前实现定位

### ReelFlow 分镜 Skill

目标是把剧本或创意转换成：

- 场景拆解
- 镜头表
- 摄影机调度
- 动作因果
- 连续性账本
- 参考素材分工
- 画布交接信息

### ReelFlow Seedance Skill

目标是把分镜或创意转换成：

- Seedance 2.5 生产级提示词
- 模式判断
- 参考素材角色表
- 摄影机合同
- 动作和物理描述
- 光线和材质描述
- 声音和对白层
- 连续性约束
- 反空泛检查
- ReelFlow 画布交接数据

## 当前 ReelFlow MCP 边界

当前测试 MCP 已发现的工具包括：

```text
connect_nodes
create_canvas
create_node
get_account
get_balance
get_canvas
get_node_status
list_canvases
list_models
list_projects
quote_node
rename_canvas
update_node
upload_asset
```

因此 Skill 当前采用以下策略：

- 分镜和提示词设计可以独立完成，不依赖 MCP。
- 用户要求落画布时才调用 MCP。
- 画布写入使用真实项目、画布、节点和版本信息。
- 生成提示词和真正执行生成分开报告。
- 不假设 ReelFlow 已经提供 LibTV 的 Script V2、时间线或完整视频任务接口。

## 请重点检查

### 提示词架构

- 是否明确区分创作意图、画面主体、动作、摄影机、光线、声音和约束。
- 是否能把抽象情绪转换为可见、可听或可验证的制作语言。
- 是否能控制单镜头复杂度。
- 是否能处理 T2V、I2V、V2V、R2V 和首尾帧。
- 是否能处理多镜头连续性。
- 是否能继承已经确认的角色、服装、产品和场景状态。

### 分镜架构

- 是否每个镜头都有明确叙事任务。
- 是否记录动作起点、动作过程和动作终点。
- 是否记录镜头开始状态和结束状态。
- 是否维护视线轴、空间地理和道具状态。
- 是否能从分镜自然编译到视频提示词。
- 是否避免把示例内容带入新项目。

### Seedance 2.5 适配

- 模型参数是否与提示词正文分离。
- 参考图、参考视频和音频是否分配了单一主作用。
- 摄影机运动是否包含开始、方向、速度、动机和结束状态。
- 动作是否包含原因、作用力、可见反应和结束状态。
- 光线是否包含真实光源、方向、色温和材质反应。
- 对白和口型是否包含说话人、短台词和稳定构图条件。
- 是否避免空泛质量词、关键词堆砌和重复否定。

### 企业级边界

- 是否清楚区分建议、已确认参数和工具返回的实际结果。
- 是否避免声称未执行的生成、导出或同步已经完成。
- 是否在写入画布前读取准确对象和版本。
- 是否能处理版本冲突、未知任务和结果不确定性。
- 是否保留用户原始意图并允许用户修正。
- 是否避免把平台经验写成平台保证。

## 建议评审输出

请按以下格式反馈：

```text
总体等级：通过 / 需要修改 / 不通过

必须修改：
1. ...

建议修改：
1. ...

缺失能力：
1. ...

优秀部分：
1. ...

建议新增测试用例：
1. ...
```

## 最小验收用例

### 用例一，单镜头 I2V

输入一张产品图和一句创意，要求生成 6 秒产品动态。检查产品结构、Logo、摄影机、动作终点和提示词长度。

### 用例二，多人物对话

输入两个人物、一段对白和一个室内场景。检查说话人、口型条件、视线轴、手部复杂度和反应镜头。

### 用例三，连续镜头

输入三镜头短剧。检查服装、道具、光线、动作阶段和镜头之间的结束状态传递。

### 用例四，参考素材冲突

输入人物图、场景图和动作视频。检查 Skill 是否给每份素材分配单一主作用。

### 用例五，画布交接

要求把最终提示词写入 ReelFlow 画布。检查是否先读取项目、画布和版本，是否使用真实节点 ID，是否区分写入成功与生成完成。
