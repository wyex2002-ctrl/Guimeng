# 归梦 v2.26 魔改维护工程

**本地版本 v1.404。** 「来世续缘」血花落照每次触发的红、绿毒共用一次时长抽取。召唤骷髅、召唤神兽及超强版本在召出时记下主角的七系攻击元素合计，用于后续伤害和双防继承。[本地验证记录](docs/reports/validation_v404_test.json)

**当前发布版本 v1.402。** 「来世续缘」累计更新元素系统与极品词条，调整自动拾取出售规则，加入可开关的倍率测试，并修复整理、合堆、拆分和仓库操作。

[版本说明、验证记录和下载](docs/v1.402.md) · [工程状态](PROJECT_STATUS.md) · [工程清单](maintenance/manifest.json)

开发者可从完整维护工程解压后运行 `python -B maintenance/patch_v402_test.py`。使用游戏的 32 位 LuaJIT 2.0 运行 `python -B maintenance/verify_v402_test.py --runtime $luaJit20Executable`。包内《维护包_构建说明.md》列出了依赖和校验值。

## 历史版本

[v1.391](docs/v1.391.md) · [下载历史](https://github.com/wyex2002-ctrl/Guimeng/tree/downloads)
