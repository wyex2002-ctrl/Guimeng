# 归梦 v2.26 魔改维护工程

**当前本地及发布版本 v1.432。** 「来世续缘」更新同一件装备时保留原 ID。两件独立装备的 ID 确认重复时，给本次更新的装备分配新 ID。[验证记录](docs/reports/validation_v432.json)

[版本说明与验证](docs/v1.432.md) · [工程状态](PROJECT_STATUS.md) · [工程清单](maintenance/manifest.json)

[玩家补丁](https://raw.githubusercontent.com/wyex2002-ctrl/Guimeng/downloads/%E5%BD%92%E6%A2%A6v2.26_%E9%AD%94%E6%94%B9%E8%A1%A5%E4%B8%81_v1.432.zip) · [完整维护工程](https://raw.githubusercontent.com/wyex2002-ctrl/Guimeng/downloads/Guimeng_v1.432_maintenance.zip) · [SHA-256 校验值](https://github.com/wyex2002-ctrl/Guimeng/blob/downloads/checksums_v432.json)

完整维护工程解压后运行 `python -B maintenance/patch_v432.py`。用游戏的 32 位 LuaJIT 2.0 运行 `python -B maintenance/verify_v432.py --runtime $luaJit20Executable`。

**v1.431 历史本地版本。** 修复更新道具、坐骑批次初始化、首次附魔和覆盖附魔后的物品签名误退。[验证记录](docs/reports/validation_v431.json)

**v1.430 历史本地版本。** 「来世续缘」自动拾取绿档新增自动出售普通怪物材料（同步保留白装自动出售及合批入账），更新悬停说明与出售提示。[验证记录](docs/reports/validation_v430.json)

**v1.429 历史本地版本。** 移除 HP/MP 喝药滑块轨道上的红/蓝/黄档位竖线与图例说明，删除悬停气泡中的技能/装备加成汇总行及各药水回复量数值，仅保留各档药水正好回满的百分比显示。[验证记录](docs/reports/validation_v429.json)

**v1.428 历史本地版本。** 修正滑块与倍率按钮悬停气泡的绝对坐标标志（`fixed=true`）使提示紧贴鼠标并防出屏；同时修正佣兵/主角喝药选择框在缺失配置时 `选中` 为 `nil` 导致界面显示 ON 却不自动喝药的问题，补齐 `nil -> false` 规范化后放入药水即可立即自动触发。[验证记录](docs/reports/validation_v428.json)

**v1.427 历史本地版本。** 系统辅助页与佣兵设置界面在 HP/MP 喝药比例滑块上按当前技能（运气术）与装备（红/蓝恢复量）加成绘制各药水正好回满档位刻度线，悬停滑块可查看对应回复值与百分比；同时核实主角与佣兵低蓝自动使用复合药路径正常。[验证记录](docs/reports/validation_v427.json)

**v1.426 历史本地版本。** 系统辅助页与佣兵设置界面在滑块右侧显示当前百分比及按最大生命/法力计算的触发数值；修复“倍率”开关按钮外观并支持状态自动保存。[验证记录](docs/reports/validation_v426.json)

**v1.425 历史本地版本。** 「来世续缘」七把主角与佣兵通用武器的蓝字说明统一为「主角（近战）/佣兵（远程）」。[验证记录](docs/reports/validation_v425.json)

## 历史版本

[v1.423](docs/v1.423.md) · [v1.417](docs/v1.417.md) · [v1.416](docs/v1.416.md) · [v1.415](docs/v1.415.md) · [v1.414](docs/v1.414.md) · [v1.410](docs/v1.410.md) · [下载历史](https://github.com/wyex2002-ctrl/Guimeng/tree/downloads)
