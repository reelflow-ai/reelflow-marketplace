---
name: reelflow-storyboard
description: Turn a ReelFlow story or script into a storyboard, timed shot list, scene breakdown, or revised continuity plan. Use for multi-shot planning, connecting accepted takes and propagating edits across shots.
---

# ReelFlow 分镜与连续性

先判断用户要场景拆解、镜头表、每镜提示词、续写还是画布操作。优先交付所选内容，沿用已确认的镜号、原词、时长、素材标签和否决项。示例只用于说明方法，不能带入新项目。创作可完全离线进行。

## 制作顺序

1. 记录项目目标、观众、平台、画幅、总时长和不可改动项。按场景整理冲突、人物目标、空间入口、前中后景、时间天气、光源、道具与声音。把假设和确认分开，只有影响故事走向或可行性的缺口才需要先确认。
2. 按信息揭示、动作因果、对白停顿和反应拆镜。每镜一个主要叙事任务，说明观众能看见的变化和切换理由。把“焦虑”等抽象意图转为具体表演。复杂手势、交接和转身分拍安排。
3. 建立镜头表。每镜保留场景和稳定镜号、时长或范围、主体、起点、触发与动作过程、终点、景别角度、起止构图、运镜时机方向速度和动机、视线轴、光源色温与材质、对白与声音、下镜接点。长表可把共同条件放在场景行，逐镜仅写差异。复杂调度按[摄影机与表演](../reelflow-camera-direction/SKILL.md)处理。
4. 每镜结束立即更新状态，再写下一镜。连接镜头、续写、回看样片和局部改稿先读[逐镜连续性](references/continuity.md)。计划与观察分开，已接受且有依据的实际结尾优先。未拍镜头可以提前规划，明确属于草案。
5. 逐镜检查因果、动作进度、道具归属、服装、视线、光线、声音、首尾状态和总时长。台词和动作并行时按实际时间跨度计算。转场重叠只计一次。超预算先给出拆分或删减可选项，保留用户锁定条件。
6. 多参考按[参考分工](../reelflow-seedance-prompt/references/references.md)逐一指定唯一主作用和排除项。要求逐镜提示词时按[提示词入口](../reelflow-seedance-prompt/SKILL.md)逐镜转换，保持镜号和版本可追溯。用户要成稿时交付正文，不能只给编写入口。

## 交付

- 默认按需要给出场景概览、镜头表和关键连续性变化，标注暂定项与冲突。只改一镜时给出改动与受影响范围。无需展示内部账本。
- 结构化交接或回归检查可用[共享镜头格式](schemas/sequence.schema.json)和[离线校验脚本](scripts/validate_sequence.py)，调用方式见[逐镜连续性](references/continuity.md)。自然语言创作不依赖脚本或本地文件。
- 保存、更新、报价、提交或读取真实画布前先按[操作入口](../reelflow-use/SKILL.md)执行。保持镜号与服务端节点 ID 分离。写入普通节点仅报告节点结果。未提供的时间线、结构化剧本或生成能力保留为离线内容。

涉及情绪递进、反转、长剧情、广告或音乐节奏时先读[节奏与剪辑](references/edit.md)。把每次切镜的原因落到观众新看到的信息，保留可供下一镜继承的动作阶段。
