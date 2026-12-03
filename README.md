# 归梦 v2.26 魔改维护工程

**当前发布版本 v1.409。** 「来世续缘」怪物掉落按原顺序查找所需落点，蓝档逐件检查后合并普通金币入账。累计包含寄存器空洞修复、攻击元素强化显示、仓库空位修复、19×19 拾取范围和 2.7 秒自动拾取。

[版本说明、验证记录和下载](docs/v1.409.md) · [工程状态](PROJECT_STATUS.md) · [工程清单](maintenance/manifest.json)

完整维护工程解压后可运行 `python -B maintenance/patch_v409.py`。使用游戏的 32 位 LuaJIT 2.0 运行 `python -B maintenance/verify_v409.py --runtime $luaJit20Executable`。包内《维护包_构建说明.md》列出了依赖和校验值。

## 历史版本

[v1.404](docs/v1.404.md) · [v1.402](docs/v1.402.md) · [下载历史](https://github.com/wyex2002-ctrl/Guimeng/tree/downloads)
