# 归梦 v2.26 魔改维护工程

当前维护版本为 **v1.360 烧心版**。来世续缘存档、快存和装备使用新的校验密钥，请新建角色。

[工程状态](PROJECT_STATUS.md) · [GitHub 历史下载](https://github.com/wyex2002-ctrl/Guimeng/tree/downloads)

### 本地构建

解压私有维护包。本版构建使用包中的 `maintenance/game_v359.res` 和 `maintenance/.local/ac_secret_v360.txt`。请妥善备份该本地配置，之后构建继续使用同一份配置。也支持通过构建环境变量 `GUIMENG_AC_SECRET_V360` 提供配置。

```bash
python3 maintenance/patch_v360.py
python3 maintenance/test_v360.py
python3 maintenance/package_v360.py
```

私有维护包及游戏资源内包含验签所需的数据，通过私下渠道传递。
