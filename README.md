# 归梦 v2.26 魔改维护工程

**v1.389 已同步。** 修复「来世续缘」正常学书和技能刷新引起的防护误退。[版本说明及下载](docs/v1.389.md)

**v1.388 已同步。** 修复「来世续缘」技能、转职和堆叠的防护误判。[版本说明和下载入口](docs/v1.388.md)

**v1.382 已同步。** 客户端目标帧率为 60 FPS。[版本说明和下载入口](docs/v1.382.md)

**v1.379 快存优化源码已同步。** [改动、实测结果与私有构建说明](docs/v1.379.md)

## v1.361 历史资料

当前维护版本为 **v1.361 烧心版**。来世续缘存档、快存和装备更换了签名密钥，请在独立存档目录新建角色。

[工程状态](PROJECT_STATUS.md) · [GitHub 历史下载](https://github.com/wyex2002-ctrl/Guimeng/tree/downloads)

### 本地构建

解压私有维护包。v1.361 沿用 v1.360 的构建逻辑，使用包中的 `maintenance/game_v359.res` 和 `maintenance/.local/ac_secret_v361.txt`。请妥善备份该本地配置，之后构建继续使用同一份配置。也支持通过私有构建环境变量 `GUIMENG_AC_SECRET_V361` 提供配置。

```bash
python3 maintenance/patch_v361.py
python3 maintenance/package_v361.py
```

打包脚本直接读取新生成的玩家 ZIP 做存档、读档与快存恢复验证。Windows 上给打包命令加 `--runtime` 并传入官方 LuaJIT 2.0 可执行文件路径。需要单独复验时，运行 `python3 maintenance/test_v361.py <玩家ZIP>`。

私有维护包及游戏资源内包含验签所需的数据，通过私下渠道传递。密钥明文保存在私有构建配置中。
