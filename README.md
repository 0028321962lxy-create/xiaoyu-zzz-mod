# 🐟 小鱼 ZZZ Mod

【[English](#english)】 | 【[简体中文](#chinese)】

---

## ⬇️ 下载 / Download

**[👉 点这里下载安装包 (103 MB)](https://github.com/0028321962lxy-create/xiaoyu-zzz-mod/releases/download/v1.0.0/xiaoyu-zzz-mod-setup-1.0.0.exe)**

双击安装即可，默认装到 `D:\小鱼ZZZ Mod\`，无需管理员权限。

---

## English

A lightweight, standalone mod manager for **Zenless Zone Zero** with a built-in
launcher (no need to open XXMI Launcher every time).

### Features

- 🖼️ **Browse over 10,000 mods** with built-in thumbnails — no internet needed
- 🔍 Instant search & filtering
- ✅ **Enable / disable mods** with one click
- 🚀 **Launch the game with mods injected** — our own injector, not XXMI Launcher
- ⚡ **Hot-reload**: press `F10` in-game to apply changes instantly (no restart)
- 📦 Standalone installer — no Python required

### Requirements

- Windows 10 / 11 (64-bit)
- Zenless Zone Zero installed
- **XXMI Launcher** must be installed and ZZMI deployed
  → <https://github.com/SpectrumQT/XXMI-Launcher/releases>

> 小鱼 ZZZ Mod does **not** redistribute any game assets or mod files.
> It only manages files you have already installed and provides a convenient
> launch button.

### Usage

1. Download the [installer](https://github.com/0028321962lxy-create/xiaoyu-zzz-mod/releases/download/v1.0.0/xiaoyu-zzz-mod-setup-1.0.0.exe) from the [Releases](../../releases) page.
2. Run it (administrator is required for the launcher).
3. Click **▶ 启动游戏** to launch the game with mods injected.
4. Browse mods, click **启用 / 禁用** to toggle them.
5. Switch back to the game and press `F10` — changes apply immediately.

### Building from source

```bash
pip install pillow pyinstaller
python build.py
```

Output: `dist/小鱼ZZZMod.exe`

### License

[MIT](LICENSE)

---

## Chinese

**《绝区零》轻量级独立 Mod 管理器**，内置启动器，不用每次打开 XXMI Launcher。

### 功能

- 🖼️ **内置 10,000+ mod 预览图**，无需联网即可浏览
- 🔍 即时搜索与筛选
- ✅ **一键启用 / 禁用**
- 🚀 **自带注入器启动游戏**，不依赖 XXMI 界面
- ⚡ **热重载**：回到游戏按 `F10` 立即生效，无需重启
- 📦 单文件 EXE，无需安装 Python

### 前置要求

- Windows 10 / 11（64 位）
- 已安装《绝区零》
- **必须已安装 XXMI Launcher 并部署 ZZMI**
  → <https://github.com/SpectrumQT/XXMI-Launcher/releases>

> 本软件**不分发**任何游戏资源或 mod 文件，只管理你本机已安装的内容，
> 并提供一个方便的启动按钮。

### 使用方法

1. 从 [Releases](../../releases) 下载 `小鱼ZZZMod.exe`
2. 运行（启动器需要管理员权限）
3. 点 **▶ 启动游戏**，自动注入 mod 并启动
4. 浏览 mod，点 **启用 / 禁用** 切换
5. 切回游戏按 `F10`，立即生效

### 从源码构建

```bash
pip install pillow pyinstaller
python build.py
```

输出：`dist/小鱼ZZZMod.exe`

### 常见问题

**Q: 提示「未安装 XXMI Launcher」？**
A: 请先安装 XXMI Launcher，在其中选择 ZZMI 并完成部署。

**Q: 按 F10 没反应？**
A: 确认游戏窗口处于前台（有焦点）。F10 是 ZZMI 的全局重载快捷键。

**Q: 模型破碎/花屏？**
A: 同一个角色同时启用了多个 mod。请只保留一个。

**Q: 游戏闪退？**
A: 检查 mod 是否与当前游戏版本兼容，先禁用全部 mod 再逐个启用排查。

### 许可证

[MIT](LICENSE)
