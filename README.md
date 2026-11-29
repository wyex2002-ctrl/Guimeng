# 归梦 v2.26 魔改维护工程

当前版本为 **v1.359 烧心版**。本次修复来世续缘存档在生成校验头失败后仍可能覆盖已有存档的问题。

- [GitHub 历史下载](https://github.com/wyex2002-ctrl/Guimeng/tree/downloads)
- [工程状态](PROJECT_STATUS.md)

### 构建 v1.359

首次构建时，用之前私下保存的完整维护包初始化本地签名配置。脚本自动读取原配置到 Git 忽略的 `maintenance/.local/ac_secret.txt`。该文件及原始维护包需私下保存。

```powershell
python maintenance/ac_build_secret.py "D:/path/Guimeng_v1.359_maintenance.zip"
```

把原维护包中的 `maintenance/game_v358.res` 放到工程的同一路径。以后只要本地签名配置还在，就从下面的命令开始。构建后的资源内包含本地验签所需的数据，请私下传递生成的补丁与完整维护包。

```bash
python3 maintenance/patch_v359.py
python3 maintenance/test_v359.py
python3 maintenance/package_v359.py
```
