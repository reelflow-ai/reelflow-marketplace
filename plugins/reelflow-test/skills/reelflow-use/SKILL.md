---
name: reelflow-use
description: Use when the user wants to read or edit ReelFlow projects, canvases, nodes, models, quotes, or stored media through the ReelFlow MCP connection.
---

# ReelFlow 使用入口

通过当前连接的 ReelFlow MCP 工具完成项目、画布和媒体节点操作。

## 运行前检查

- 先确认 ReelFlow MCP 已连接并完成 OAuth 授权。
- 需要项目操作时，先调用 `list_projects` 获取用户可访问的项目。
- 使用项目时保留服务端返回的精确 `project_id`。
- 读取画布后保留 `canvas_id`、`workspace_id` 和 `document_revision`。
- 修改画布前使用服务端返回的版本字段，避免覆盖其他编辑。

## 工具路由

- 项目发现使用 `list_projects`。
- 画布发现使用 `list_canvases`。
- 画布读取使用 `get_canvas`。
- 节点创建使用 `create_node`。
- 节点更新使用 `update_node`。
- 节点连线使用 `connect_nodes`。
- 节点结果和状态使用 `get_node_status`。
- 模型发现使用 `list_models`。
- 生成前报价使用 `quote_node`。
- 账户和余额查询使用 `get_account` 和 `get_balance`。

## 写入和计费

- 创建或修改画布前先读取最新版本。
- 生成前先展示报价信息，并等待用户确认。
- 不把报价当作生成结果。
- 付费操作使用稳定的客户端请求标识，并避免未知状态下重复提交。
- 当前测试插件只连接测试环境，不把测试地址替换成生产地址。

## 结果核验

- 工具返回成功不等于媒体已经生成完成。
- 使用 `get_node_status` 读取节点的运行状态和结果。
- 有预览地址时，先确认状态和结果后再向用户报告完成。
- 遇到版本冲突时重新读取对象，保留用户本次修改意图后再处理。
