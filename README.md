# BBDown_GUI
BBDown的图形化版本 - 哔哩哔哩(B站)视频下载、音频下载、字幕下载 - bilibili video download

> **本版 v1.2.1**（适配 BBDown 1.7 系列并兼容 1.6.3，改版：arika-xsf）
> 配套浏览：原版仓库 https://github.com/1299172402/BBDown_GUI ｜ 本版仓库 https://github.com/arika-xsf/BBDownGUI

## v1.2.1 更新

- 改进日志解码、增量显示和任务窗口关闭流程。
- 统一登录工作目录，增加登录超时提示。
- 异步探测 BBDown 能力，支持解析带 ANSI 颜色的帮助文本。
- 改进参数传递、配置读写和输入校验。

## 本版特性（v1.2.1）

原 BBDown 的 GUI [1299172402/BBDown_GUI](https://github.com/1299172402/BBDown_GUI) 已经 3 年多没有更新了，[nilaoda/BBDown](https://github.com/nilaoda/BBDown) 停更后，社区维护的 [aliveranme/BBDown](https://github.com/aliveranme/BBDown) 也已经更新到了 1.7.x 版本，有了诸多变动。特此在原 BBDown_GUI 基础上更新，适配新 BBDown 并兼容老版。

- **发布包不捆绑 `BBDown.exe`**：BBDown 更新频繁，请自行下载后放到 `BBDown_GUI.exe` 同目录（或在界面“浏览”选择）；未放置时界面会明确提示
- **不绑定单一 BBDown 版本**：需要时在后台读取 `BBDown.exe --help` 获取版本号与选项/子命令能力
  - 社区维护版 **1.7 全系列**（1.7.0 ~ 1.7.13，1.7.13 已实测）与 1.6.4 ~ 1.6.22：按该版本 `--help` 实际列出的选项/子命令自动适配
  - 原版 **1.6.3**（已实测）：简易模式完整可用；高级选项里它不支持的 1.7 新功能会自动忽略并提示
- **统一使用各版本通用的长选项**：`--use-tv-api / --use-app-api / --use-intl-api`、`--only-show-info`、`--interactive`、`--download-danmaku` 等（顺带修复旧 GUI 的 `-intl` 在 1.7.13 上不能启用国际端的问题）
- **子命令面板按版本检测**：`live / article / watchlater / sub` 需要社区版 1.6.4+；原版 1.6.3 只有 `login / logintv / serve`，点运行会给出说明
- **高级参数**：5 组高级选项——DRM 解密、下载调优、弹幕/评论/预览、网络扩展、自定义附加参数
- **界面**：高 DPI 适配（最高 300% 缩放不重叠）、窗口可最大化、默认走 HTTPS（修正 `--force-http` 遗留的默认勾选）
- 内置组件：FFmpeg（N-111869，2023-08-31）、aria2c 1.37.0、mp4decrypt 1.4、device.wvd

## 屏幕截图

### 主界面（高级模式展开）

<img src="screenshots/main.png" width="100%">

### 子命令面板

<img src="screenshots/cmd.png" width="85%">

## 特性

- [x] 记忆下载参数（保存到同目录 `config.json`，下次启动自动恢复）
- [x] 分P选择：下载当前分P / 全部分P / 最新分P，也可指定分P列表
- [x] 常用选项优先展示，完整功能收在「高级选项」面板（DRM 解密、下载调优、弹幕/评论/预览、网络扩展、自定义附加参数）
- [x] 实时显示下载日志，支持一键停止

## 使用方法

将 BBDown 的可执行程序（`BBDown.exe`）与本 UI 程序置于同一文件夹中，直接运行即可。本仓库发布包**不包含** `BBDown.exe`，请从 [aliveranme/BBDown](https://github.com/aliveranme/BBDown/releases)（1.7 系列，推荐）或 [nilaoda/BBDown](https://github.com/nilaoda/BBDown/releases)（1.6.3）自行下载。以后 BBDown 主程序更新，直接替换 `BBDown.exe` 即可，GUI 会自动识别新版本。

## 下载

### 从 [Releases](https://github.com/arika-xsf/BBDownGUI/releases) 中下载使用 [![img](https://img.shields.io/github/v/release/arika-xsf/BBDownGUI?label=%E7%89%88%E6%9C%AC)](https://github.com/arika-xsf/BBDownGUI/releases)

Windows x64 发布包包含
- BBDown - GUI（`BBDown_GUI.exe`）
- FFmpeg（混流）
- aria2c 1.37.0（可选下载器）
- mp4decrypt + device.wvd（沿用 v1.2.0 发布包中的组件）
- aria2 和 mp4decrypt 的许可文件

不含 `BBDown.exe` 本体，请从 [aliveranme/BBDown](https://github.com/aliveranme/BBDown/releases)（1.7 系列，推荐）或 [nilaoda/BBDown](https://github.com/nilaoda/BBDown/releases)（1.6.3）自行下载后放到同目录。

## 致谢&License

- [1299172402/BBDown_GUI](https://github.com/1299172402/BBDown_GUI) — 原版 GUI（ZhiyuShang，MIT License）
- [nilaoda/BBDown](https://github.com/nilaoda/BBDown) — MIT License（已归档，最终版 1.6.3）
- [aliveranme/BBDown](https://github.com/aliveranme/BBDown) — MIT License（1.7 系列社区维护）

<!--

## 相关Repository

 - [BBDown_hk](https://github.com/1299172402/BBDown_hk)

-->
