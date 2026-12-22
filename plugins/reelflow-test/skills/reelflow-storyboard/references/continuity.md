# 逐镜连续性与改稿

## 同一份记录贯穿分镜、提示词、回看片段与画布

- 项目保留确认项、假设和否决项。为每个镜头分配稳定的 `shot_id` 和从 1 开始的 `revision`，重排不改镜号。记录 `scene_id`、`purpose`、`duration_s`、`start`、`end`，并在 `beats` 逐拍标触发、动作和可见结果。平台尚未核实时，时长是创作目标。
- 状态用稳定键表达可比较事实，如衣着、人物自身持物手、门的开度、道具位置、空间光源、朝向与视线。未知用 null，不把没看见写成不存在。锁定项列入 `locks`，允许变化写明原因。每镜从前一镜有效终点复制仍相关的状态，更新发生变化的键，其余保持。
- `join` 取 start（首镜）、continuous（连续接点）或 transition（跳时、换场或有依据的状态改变）。连续接点检查所有上镜状态键。发生改变须有可见动作、转场或明确时间省略，记录 `bridge`。不能用转场标签掩盖意外跳变。
- `beats` 中的 `id` 表示一次具体事件。同一动作确需再次发生时使用新的事件编号，说明触发条件。为已发生、当前发生、后续保留的节拍分别记账。逐镜提示词只写当前镜头允许的动作。
- 同一修订下绑定 `prompt` 及其参考标签和参数来源，必要时附 `delivery` 的真实目标和本次结果证据。镜头记录内的字段属于内部格式，不能原样作为工具参数。

## 观察优先级

1. 新项目先按计划写，后镜为草案。用户要接续真实片段时查看已接受的素材、末帧或用户明确确认的结束事实，记录来源，不能只凭原提示词推断。
2. `take` 记录来源、对应修订、判定、完整实际终点和已完成事件，包括提前完成的事件。拒绝或待审片段保留为候选，不覆盖已确认记录。优先采用同版已接受的实际状态。身份或连续性锁定项发生偏差时先明确是接受变化还是重做。
3. 例如原计划下一镜“把卡插入槽口，再按确认键”。若已接受的上镜卡已插入，将插卡事件计入完成项，下一镜从指尖移向确认键开始。若槽口被遮挡，只标未知。可先给不同承接方案，关键事实确认前不提交依赖它的镜头。
4. 回看检查场景、人物、服装、物理接触、产品文字、时长、台词与口型、实际终点及可辨识程度。区分用户接受、仅看过、无法访问三种证据。不要声称检查过未见画面。

## 改稿

从用户最新改动开始，保留旧版记录，更新受影响镜头的修订号。对照前镜实际终点和当前起点，必要时补一拍换手或交接。沿后续镜头追踪改变的状态键和依赖事件，直到原有接点重新成立。同步重写受影响的正文和引用，旧样片、节点结果与报价只归旧版本。未受影响镜头和已确认片段保持原样。修改草案不自动同步画布。

## 结构化交接 v2

- 离线项目使用本地 sequence_id、递增 sequence_revision、来源稿 source_revision 及带时区的 created_at、updated_at。在线定位后成组填写 project_id、workspace_id、canvas_id，禁止猜测。镜头 revision 改动时旧 take、prompt 和 delivery 留在原快照。只改文案也要增加 prompt_revision，并使旧交付失效。
- completed 每项含 event_id、source_shot_id、source_revision 和 evidence_type（user、frame 或 video）。来源必须指向当前或先前已登记的具体节拍。若样片提前完成未来事件，在实际发生镜的 take.observed_beats 补录有时间和动作的观察节拍，再引用它，并从后续计划移除该事件。保留原计划供对比。无法确认时用 null 记录状态，不写完成事件。
- requested、suggested、verified 是参数名到来源记录的映射。记录 value、source、source_revision、verification_kind。用户要求用 user，建议用 proposal。已核验参数还需 model_id、verified_at 和 model_schema 或 tool_result 来源。模型名出现在列表里不能证明参数组合可用。
- delivery 关联真实目标、sequence_revision、镜头 revision、prompt_revision 和文档版本。已提交时另存模型、配置指纹、报价、请求和幂等标识。已验证结果再附任务、结果标识及证据。平台不提供时保留未知，不能用示例 ID 填充。
- v1 记录仅供回看。升级时从可信来源补齐版本和事件证据，无法回溯的部分保留离线草案，禁止推测迁移。

## 离线校验

对需要结构化交接的项目，从本 Skill 目录运行 `python3 scripts/validate_sequence.py 交接.json`。需要 Python 3.9+ 和 jsonschema 4.18+。无依赖时按上述清单人工核对，不能声称已运行。脚本按数组顺序检查完整序列，独立镜使用 start 并在起点写全必要条件。校验 continuation 时要包含已接受的前镜和本镜，标为 continuous 且承接状态明确。未核实的续写方案作为条件草案保留。

示例为最小计划镜，字段详见[共享镜头格式](../schemas/sequence.schema.json)。

```json
{"schema_version":"2.0","sequence_id":"demo","sequence_revision":1,
 "source_revision":"brief-1","created_at":"2026-12-21T00:00:00Z",
 "updated_at":"2026-12-21T00:00:00Z","shots":[{"shot_id":"A1","revision":1,"scene_id":"A","join":"start",
 "purpose":"看见门被风推开","duration_s":3,"start":{"door":"closed"},
 "end":{"door":"half_open"},"beats":[{"id":"gust","start_s":0,"end_s":3,
 "action":"风压推动门扇，门在半开处停住"}]}]}
```

校验只覆盖记录中的结构和可计算条件。对叙事、动作可拍性、实际平台支持、图像身份和声音质量仍需人工或有证据的样片复核。
