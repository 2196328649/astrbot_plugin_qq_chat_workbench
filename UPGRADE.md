# 旧版升级指南

本指南适用于从 0.2.x 升级到 0.3.x，并需要保留原有聊天、图片和待审回复的用户。

1. 停用旧插件，备份整个 `data/plugin_data/astrbot_plugin_super_admin/`，包括数据库、SQLite 附属文件和 `media/`。将备份放在插件目录之外。
2. 在面板卸载旧版，**不要勾选删除插件数据**。重启 AstrBot，再按[仓库地址](https://github.com/2196328649/astrbot_plugin_qq_chat_workbench)或 ZIP 安装。不要同时保留两份插件代码。
3. 新版首次启动会将旧数据目录迁移到 `data/plugin_data/astrbot_plugin_qq_chat_workbench/`。打开工作台，核对原有聊天、已保存的图片和待审回复。

如果两个数据目录同时存在，插件会停止加载，不合并或覆盖数据。请停机备份两份，再将选定的一份放在 `data/plugin_data/astrbot_plugin_qq_chat_workbench/`，另一份移出 `plugin_data`，然后重载插件。

面板自带页面不需要改设置。自行调用接口的脚本应使用 `/api/plug/astrbot_plugin_qq_chat_workbench/` 前缀，例如 `/api/plug/astrbot_plugin_qq_chat_workbench/state`。旧接口不再注册。
