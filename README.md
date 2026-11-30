# 归梦 v2.26 魔改维护工程

## 最新发布 · v1.391

「来世续缘」自动拾取三档的悬停标题统一为「【拾取】」，标题和正文分别使用白、绿、蓝。Alt 手动拾取按白档规则处理。[源码、验证记录和下载](docs/v1.391.md) · [工程状态](PROJECT_STATUS.md)

构建与验证入口见[工程清单](maintenance/manifest.json)。构建资源与运行时说明见完整维护工程。

## 历史版本

### v1.390

统一「来世续缘」自动拾取三档悬停说明。蓝档出售白装和 1～4 词条装备，5 条及以上按正常拾取规则处理。[源码、验证记录和下载](docs/v1.390.md) · [工程状态](PROJECT_STATUS.md)

构建与验证入口见[工程清单](maintenance/manifest.json)。构建资源与运行时说明见完整维护工程。

### v1.389

修复「来世续缘」正常学书和技能刷新引起的防护误退。[源码、验证记录和下载](docs/v1.389.md) · [工程状态](PROJECT_STATUS.md)

构建与验证入口见[工程清单](maintenance/manifest.json)。构建用的资源和运行时配置说明见当版完整维护工程。

**v1.388。** 修复「来世续缘」技能、转职和堆叠的防护误判。[版本说明和下载入口](docs/v1.388.md)

**v1.382 已同步。** 客户端目标帧率为 60 FPS。[版本说明和下载入口](docs/v1.382.md)

**v1.379 快存优化源码已同步。** [改动、实测结果与私有构建说明](docs/v1.379.md)

### v1.361 历史资料

**v1.361 烧心版**在当时更换了「来世续缘」存档、快存和装备的签名密钥。复现该版时，请使用独立的存档目录。

[GitHub 下载归档](https://github.com/wyex2002-ctrl/Guimeng/tree/downloads)

#### v1.361 历史构建

在 v1.361 归档工程中运行以下命令。v1.361 沿用 v1.360 的构建逻辑，使用包中的 `maintenance/game_v359.res` 和 `maintenance/.local/ac_secret_v361.txt`。请妥善备份该本地配置，之后构建继续使用同一份配置。也支持通过私有构建环境变量 `GUIMENG_AC_SECRET_V361` 提供配置。

```bash
python3 maintenance/patch_v361.py
python3 maintenance/package_v361.py
```

打包脚本直接读取新生成的玩家 ZIP 做存档、读档与快存恢复验证。Windows 上给打包命令加 `--runtime` 并传入官方 LuaJIT 2.0 可执行文件路径。需要单独复验时，运行 `python3 maintenance/test_v361.py <玩家ZIP>`。

私有维护包及游戏资源内包含验签所需的数据，通过私下渠道传递。密钥明文保存在私有构建配置中。
