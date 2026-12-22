# 宿主接入和操作证据

在线验收先读取实时工具结构。下述映射来自开发接口约定，部署版本可能不同。授权只读时只用明确允许的查询，不允许询价、写入、上传、代确认或提交。OAuth 失败时停止在线分支，提示从客户端重新授权。

## 受控写入

宿主将[统一入口](../scripts/guarded_canvas.py)的 execute 作为分镜节点写入入口。调用方从可信授权界面锁定完整序列和单次操作，独立计算 `fingerprint({"sequence": sequence, "operation": operation})`，将其作为 authorized_digest 传入。摘要用于比对被授权的内容，不具备认证功能。不得让模型自签授权。宿主必须限制原始写工具的访问，插件说明本身无法在宿主外强制拦截调用。

- call 是宿主提供的同步 MCP 适配器，接收工具名和参数，返回含 structuredContent 的结果。先核实环境、权限、实时 Schema、非计费副作用和节点类型。禁止适配器自动重试写请求。未提供适配器、授权或校验依赖时停止受控写入，只给出草案。
- 每次传入完整 v2 序列，包含真实项目、工作区与画布。operation 包含 operation、shot_id、revision、sequence_revision、document_revision、request_id、idempotency_key。ID 与版本沿用接口字符串。journal 使用宿主私有且跨进程持久的 SQLite 路径，每个环境和租户隔离。在受控入口中按镜逐项执行，每次写前刷新版本和授权范围。
- 创建节点需宿主已按模型校验的 template，内含 node_type、position、size、config。更新只写指定 node_id 的 config.prompt，要求 edit_version。连线需 source_node_id、目标 node_id、input_binding。新建与连线用 client_id 和 expected_document_revision，更新用 expected_edit_version。禁止给不支持的工具自行附加幂等字段。
- 校验序列 → 核对操作与授权 → 核对项目下的画布、版本和目标 → 持久化预留请求 → 执行一次 → 回读 → 记录证据。相同请求或幂等键只允许核对。超时、进程中断或部分完成后，先对原请求回读和人工核对。禁止换键重发。SQLite 仅约束共享同一数据库的执行者，服务端仍需并发和幂等保障。
- 只有节点摘要时无法证明正文相同。返回 prompt_unverified 时逐项说明已确认的版本与未核实的正文。不能为核验重复写入。连接只核实可辨识的边。此入口不承担创建画布、任意节点修改或付费提交。

## 决策脚本

从本 Skill 目录向 `python3 scripts/next_step.py` 的标准输入发送 JSON。输出 action、reason、safe_to_retry、required_evidence。safe_to_retry 指能否原地重放写入，本版始终禁止自动重放。read_back 只允许查证。示例：

```json
{"intent":"save","write":"unknown"}
```

冲突时传 write=conflict 和 snapshot，其中 before、current、desired 为扁平对象。缺失字段与显式空值分开，无法区分新增字段和服务端未返回时保留未知。partial 按节点与边回读，检查已有步骤后仅对已证实缺失且获授权的独立变更重新规划。

## 报价和结果

使用[版本关联函数](../../reelflow-storyboard/scripts/lineage.py)的 quote_config(sequence, shot, node) 从已校验记录和真实目标生成本地配置。提交、运行或核验状态下交付记录的 config_fingerprint 必须与该快照匹配。修改正文、引用、参数或修订号后重新询价。此指纹仅用于本地比对，不替代服务端签发的报价。

仅在用户明确要求且授权允许时询价。config 含 project_id、workspace_id、canvas_id、node_id、edit_version、input_revision、model_id、mode、body、parameters 与有序 references。把实际时长、数量、比例、分辨率等全部计价参数及来源修订纳入。用实时的 expected_edit_version 和 expected_input_revision 询价。宿主在获取报价时保存原配置的 fingerprint，映射 quote_ref 到内部 quote_id，保留 estimated_credits、expires_at 和版本。不得用改稿后的配置反向补签旧报价。将返回的私有 approval_url 交给用户本人确认，禁止代为确认。

approval 必须来自可信审批结果，绑定原 quote_ref、config_fingerprint、estimated_credits、expires_at。check_submission_inputs 仅表示可继续核对服务端授权，不能当作提交许可。未公开提交工具时明确未提交。只有本次 request_id、task_id、node_id 均可关联且结果非过期时，才能确认本次输出身份。仅有 active_task_id、runtime_version 或旧链接时保留未核验。核验输出身份后仍要另行检查样片质量。
