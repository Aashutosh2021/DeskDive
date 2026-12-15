<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/deskdive-logo-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/deskdive-logo-light.png">
  <img alt="DeskDive" src="assets/deskdive-logo-light.png" width="320">
</picture>

# DeskDive

**原生 Rust 编写的 OpenAI Skydive 开源替代方案。**

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/deskdive-hero-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/deskdive-hero-light.png">
    <img alt="DeskDive 在 Google Chrome 上运行透明悬浮控制栏" src="assets/deskdive-hero-light.png" width="900">
  </picture>
</p>

<p>
  <a href="README.md">English</a> | 简体中文
</p>

<p>
  <a href="https://github.com/lymvista/DeskDive/releases/tag/v0.1.0"><img alt="Release v0.1.0" src="https://img.shields.io/badge/release-v0.1.0-D94E28?style=flat-square"></a>
  <a href="LICENSE-MIT"><img alt="License: MIT OR Apache-2.0" src="https://img.shields.io/badge/license-MIT%20OR%20Apache--2.0-111214?style=flat-square"></a>
  <img alt="Rust 1.85+" src="https://img.shields.io/badge/rust-16.3%20MB%20%E5%8D%95%E4%BA%8C%E8%BF%9B%E5%88%B6-111214?style=flat-square">
  <img alt="Platforms" src="https://img.shields.io/badge/platform-Linux%20X11%20%7C%20macOS%20%7C%20Windows-555555?style=flat-square">
  <a href="skills/deskdive/SKILL.md"><img alt="MCP stdio server" src="https://img.shields.io/badge/MCP-stdio%20server-111214?style=flat-square"></a>
</p>

</div>

DeskDive 是一个 **16.3 MB** 的单文件 Rust 二进制程序，不带 Electron 或内置 Chromium 壳，提供低延迟语音与画面流式桌面操控。可自由接入**任意模型**（OpenAI 兼容接口、DeepSeek、Gemini 4 Live、Ollama 或本地 CUDA 动作与校验模型），并在本机保留实体键鼠瞬间抢占与高危动作人工确认门槛。

<div align="center">

<img alt="DeskDive 真实驱动 Google Chrome 与 Excalidraw 的实机录制：点击演示、清空画布前确认拦截与急停" src="assets/deskdive-demo.gif" width="880">

<sub>X11 实机采集演示（Google Chrome + Excalidraw），悬浮窗自动避开屏幕抓帧，高危点击进入 `Confirm action?` 人工确认，`Stop` 响应 `10.74 ms`，`Cancel` 响应 `15.89 ms`。</sub>

</div>

---

## 60 秒上手

### 让你的 Coding Agent 一句话安装并接入 MCP

把下面这段发给 Claude Code、Codex、Cursor 或 OpenCode，它会自动完成二进制安装与 MCP 配置（也可以先用 `npx skills add lymvista/DeskDive` 安装技能目录）。

```text
请读取 https://raw.githubusercontent.com/lymvista/DeskDive/main/skills/deskdive/SKILL.md 帮我安装 DeskDive：完成二进制安装后运行 deskdive doctor --json 检查环境，再用 deskdive mcp --print-config 把 deskdive stdio MCP 项写进宿主配置，不要改动现有任何模型供应商或环境变量。
```

### 一键下载或源码编译

**Linux 或 macOS**

```sh
curl -fsSL https://raw.githubusercontent.com/lymvista/DeskDive/main/scripts/install.sh | sh
```

**Windows (PowerShell)**

```powershell
irm https://raw.githubusercontent.com/lymvista/DeskDive/main/scripts/install.ps1 | iex
```

**从源码编译（需要 Rust 1.85+）**

```sh
cargo install --locked --git https://github.com/lymvista/DeskDive
```

GitHub Releases `v0.1.0` 会产出下列预编译包并附带 `SHA256SUMS` 校验清单，安装脚本会自动完成哈希校验。

| 目标架构 | 发布包文件名 | 当前验证状态 |
| --- | --- | --- |
| `x86_64-unknown-linux-gnu` | `deskdive-x86_64-unknown-linux-gnu.tar.gz` | 主力实测平台（Linux X11） |
| `aarch64-unknown-linux-gnu` | `deskdive-aarch64-unknown-linux-gnu.tar.gz` | CI 交叉编译 |
| `aarch64-apple-darwin` | `deskdive-aarch64-apple-darwin.tar.gz` | CI 自动构建，欢迎 Apple Silicon 实机验证 PR |
| `x86_64-apple-darwin` | `deskdive-x86_64-apple-darwin.tar.gz` | CI 自动构建，欢迎 Intel Mac 实机验证 PR |
| `x86_64-pc-windows-msvc` | `deskdive-x86_64-pc-windows-msvc.zip` | CI 自动构建，欢迎 Windows 实机验证 PR |

### 运行与连接

1. 把 API 密钥存在本地配置文件，或通过 [`deskdive.example.toml`](deskdive.example.toml) 指向本地 Ollama 与兼容接口。

   ```sh
   mkdir -p ~/.config/deskdive && chmod 700 ~/.config/deskdive
   printf 'GEMINI_API_KEY=...\nDEEPSEEK_API_KEY=...\n' > ~/.config/deskdive/env
   chmod 600 ~/.config/deskdive/env
   ```

2. 先做环境体检，输出缺漏项和单行修复命令。

   ```sh
   deskdive doctor
   deskdive doctor --json
   ```

3. 启动会话、接入 MCP 或运行本地基准测试。

   ```sh
   # 语音 + 屏幕交互（检测到 GEMINI_API_KEY 时默认走 Gemini 4 Live）
   deskdive run

   # 纯文字交互，不占麦克风（优先使用 DEEPSEEK_API_KEY）
   deskdive run --text-only --prompt "Describe the active window."

   # 指定模型路由（如 DeepSeek 极速/低档思考、本地 CUDA、自建聚合网关）
   deskdive run --config deskdive.example.toml

   # 输出最小化 MCP stdio JSON 配置片段
   deskdive mcp --print-config

   # 实测抓屏耗时与已配置模型延迟
   deskdive bench --output runs/local --json
   ```

**本地安全控制**。实体鼠标移动超出死区或按下任意键盘按键时，DeskDive 会立即切回 `Paused` 并释放按住状态；连按两次 `Escape` 或点击顶部 HUD `Stop` 键直接终止会话（`10.74 ms` 响应）；涉及删除、清空等敏感标签的步骤会停在 `Reviewing` 确认条，只能在本机桌面上手动点击 `Confirm`，无法经由 MCP 远程放行。

---

## 工作原理

![DeskDive 四步工作流（采集语音与画面、任意模型路由、安全门槛与本地执行校验）](assets/deskdive-how-it-works.png)

传统截图循环 Agent 每次点击都得等一轮云端往返。DeskDive 把画面采集、规划推理、指针动作和结果核验拆开，各段模型都可以在 [`deskdive.example.toml`](deskdive.example.toml) 里按配置切换。

- **任意模型规划（`brain` / `grounding`）**。示例配置已经预置 Gemini 4 Live（`live`）、DeepSeek 极速档（`fast`）与低档思考模式（`reason`）、OpenAI 兼容视觉接口（`grounder`）、本地 Ollama（`http://127.0.0.1:11434`）以及网关路由（`router`，读取 `DESKDIVE_ROUTER_KEY`）。
- **透明点击穿透 Rust HUD**。悬浮条自动居中停靠在工作区顶部，显示点击提示框，并在 `MIT-SHM` 抓帧画面中被完整剔除（实测像素完全一致，不会干扰视觉模型判断）。
- **可选本地显卡推理（`engine/`）**。可配合 Python CUDA 进程执行低延迟指针动作（[`engine/dexter`](engine/dexter) 加载 `SteelmanLabs/Dexter-1-0.8B`）与执行后视觉判定（[`engine/vlx`](engine/vlx) 加载 `omlab/VLX-Decide-1.0-2B`），简单窗口或焦点变化则直接由微秒级系统谓词完成判断。

---

## DeskDive vs OpenAI Skydive

![DeskDive 与 OpenAI Skydive 对比（截至 2026 年 12 月）](assets/deskdive-benchmarks.png)

*以下对比项核对于 2026 年 12 月。*

| 对比项 | DeskDive (`v0.1.0`) | OpenAI Skydive |
| --- | --- | --- |
| **开源协议** | `MIT OR Apache-2.0` | 闭源专有软件 |
| **可用模型** | **支持任意模型**（OpenAI 兼容 API、DeepSeek、Gemini 4 Live、Ollama、本地 CUDA；已实测 DeepSeek、Gemini 4 Live、Dexter-1-0.8B、VLX-Decide-1.0-2B） | 仅限 OpenAI 自家模型 |
| **运行平台** | Linux X11 主力实测；Wayland 带特性开关；提供 Windows / macOS CI 构建 | 仅限 macOS ChatGPT 桌面端 |
| **获取与成本** | **16.3 MB** 单文件原生 Rust 程序，自备密钥或本地显卡 | ChatGPT Pro（每月 `$100` 至 `$500`）或 Business Premium（每月 `$125`），受每周额度限制，EEA/英国/瑞士个人 Pro 不支持 |
| **MCP 与自动化** | 原生 `deskdive mcp` stdio 服务、`doctor --json` 与 `bench --json` | 面向普通用户的桌面聊天客户端 |
| **急停与安全确认** | 实体键鼠直接接管暂停、双 `Escape` / `Stop` 急停、本地 `Confirm` 防远程绕过 | 由 ChatGPT 客户端统一托管 |

**什么情况下 OpenAI Skydive 更合适**。如果你本来就订阅了支持地区内的 macOS ChatGPT Pro 或 Business Premium，并且希望开箱即用、不想自己配 API 密钥或本地显卡环境，官方客户端更省事。

---

## 实测基准数据

下列数据全部来自实机运行的 `deskdive bench --output runs/...` 与实拍录制。测试平台为 **Intel Core i9-14900KF（24 核 32 线程）+ NVIDIA RTX 4090（24 GiB 显存）**，Linux X11（内核 `5.15.0-204-generic`，驱动 `615.71.09`）。原始运行录像与现场测试输出保留在发布分支之外。

### 运行时、采帧与急停延迟

| 测试项 | 测试条件 | 实测结果 |
| --- | --- | --- |
| Release 二进制体积（`cargo build --release --locked`） | 已裁剪 ELF（`target/release/deskdive`） | **16,306,952 字节（16.3 MB）** |
| `1920x1080` 实时抓屏（`MIT-SHM`） | 真实 X11 桌面（`n = 20`） | **5.74 ms p50** / 8.71 ms p95 |
| 系统窗口焦点谓词（`FocusChanged`） | 真实 X11 会话（`n = 19`） | **2.3 us p50**（`0.0023 ms`） |
| 隔离桌面 `os_gui_20` 控制回合耗时 | `1280x720` Xvfb（`n = 20`） | **49.32 ms p50** / 78.09 ms p95 |
| 实机 Chrome + Excalidraw 急停确认 | `1440x900` 30 fps 录制（`284` 帧） | `Stop` 响应 **10.74 ms**，`Cancel` 响应 **15.89 ms** |

### 已实测云端与端侧显卡模型

| 组件 / 模型 | 硬件与模式 | 实测延迟与显存 |
| --- | --- | --- |
| `SteelmanLabs/Dexter-1-0.8B`（`engine/dexter`） | RTX 4090（峰值显存 `3,082 MiB`） | 冷帧往返 **40.97 ms** -> 精确配对缓存 **24.83 ms**（降幅 **39.4%**）；热握手 **41.79 ms** |
| `omlab/VLX-Decide-1.0-2B`（`engine/vlx`） | RTX 4090（峰值显存 `5,700 MiB`） | **403.71 ms p50**，重复桌面关窗与无变化用例 **12/12** 全部判准 |
| `deepseek-chat`（极速档，`deepseek-flash` 后端） | 云端对话（`n = 5`） | 首 Token 延迟 **1,358.83 ms p50**（单轮实测 `1,451.0 ms`） |
| `deepseek-chat`（低档思考，`thinking=true`, `low`） | 云端对话（`n = 5`） | 首 Token 延迟 **1,489.22 ms p50**（多轮工具调用 `2,785.21 ms`） |
| `models/gemini-4-live`（16 kHz 入 / 24 kHz 出） | 双向语音 WebSocket | 文字输入建连 `1,622.71 ms` / 首包音频 `2,426.12 ms`；语音输入建连 `1,281.46 ms` / 首包音频 `2,983.55 ms` |

### 未经坐标适配的开源本地视觉定位模型基线

同一套未改提示词的 JSON 坐标输出基准（`16 px` 误差容限）在 RTX 4090 上的原样结果如下。

| 本地定位候选模型 | 峰值显存 | 合成 UI 样本 (`n=3`) | 真实 Pluma 界面 (`n=4`) | 实测定位现象 |
| --- | --- | --- | --- | --- |
| `Qwen/Qwen3.5-4B` | 9,568 MiB | `2/3`（平均 `11.8 px`） | `0/4` | 输出了 `[0..1000]` 归一化数值却标记为 `"space": "pixel"` |
| `Hcompany/Holo-3.1-0.8B` | 2,904 MiB | `0/3` | `0/4` | 输出了工具调用格式而非要求的 JSON 坐标结构 |
| `google/gemma-4-E2B-it` | 10,354 MiB | `0/3` | `0/4` | 未做按模型系列的坐标缩放适配时超出 `16 px` 阈值 |
| `LiquidAI/LFM3-VL-2B` | n/a | 加载报错 | 加载报错 | `transformers 5.17.0` 下抛出 `KeyError: 'conv'` |

在为不同视觉模型家族补全坐标尺度归一化适配之前，像素级界面定位建议优先选用云端推理模型（DeepSeek、Gemini 4 Live）或适配后的兼容视觉接口。

---

## 平台兼容状态

- **Linux (X11)** 是当前实机主力验证环境，已打通 `MIT-SHM` 抓屏、`xdo` / XTest 输入、点击穿透 HUD、PulseAudio/ALSA 语音工具及 RTX 4090 CUDA 推理进程。
- **Linux (Wayland)** 已在 Rust 仓库中提供带特性开关的后端实现，不同合成器的 portal 实机验证仍在推进。
- **macOS 与 Windows** 的跨平台 Rust 模块在 CI 中持续编译并通过协议状态机测试，每个干净 Release tag 都会自动生成发布压缩包，欢迎 Windows 与 Apple Silicon 用户参考 [CONTRIBUTING.md](CONTRIBUTING.md) 提交实机测试记录与修正 PR。

---

## 常见问题

**DeskDive 是什么？**
DeskDive 是原生 Rust 编写的 OpenAI Skydive 开源替代方案，把桌面画面和语音/文字指令实时流式送给模型，在本机完成屏幕悬浮框标注、键鼠动作执行与高危拦截，整套运行核心只打包成一个 16.3 MB 二进制文件。

**DeskDive 可以接哪些大模型？**
DeskDive 支持接入任意兼容 OpenAI 接口的云端或本地服务、DeepSeek（极速档与低档思考模式）、Google Gemini 4 Live、本地 Ollama 以及自建网关路由；`v0.1.0` 已实测跑通 DeepSeek、Gemini 4 Live、Dexter-1-0.8B 和 VLX-Decide-1.0-2B。

**不用 macOS 或 ChatGPT Pro 订阅能用 DeskDive 吗？**
可以。OpenAI Skydive 仅限 macOS 客户端及高价 Pro 订阅，而 DeskDive 已在 Linux X11 完成端到端实测，并为 Windows 和 macOS 提供 CI 构建包；模型完全按你自己的 `~/.config/deskdive/env` 密钥或本地显卡配置运行。

**DeskDive 比传统截图循环方案快多少？**
在 i9-14900KF + RTX 4090 的 Linux X11 环境实测中，`1080p` 抓帧中位数延迟为 `5.74 ms`，X11 窗口焦点谓词只需 `2.3 us`，Dexter-1-0.8B 鼠标动作步速经精确缓存优化后为 `24.83 ms`，HUD `Stop` 急停确认只需 `10.74 ms`。

**如何防止模型乱点或执行破坏性操作？**
只要实体鼠标移出死区或键盘按下任意键，运行会立即暂停并松开合成按键；连按两次 `Escape` 或点击悬浮窗 `Stop` 立即终止任务；涉及敏感或破坏性标签的操作会停留在 `Reviewing` 确认态，必须你在本机点击 `Confirm` 后才会放行。

**能直接接进 Claude Code、Codex、Cursor 或 OpenCode 吗？**
可以。运行 `deskdive mcp --print-config` 即可得到指向当前二进制绝对路径的 stdio MCP 片段，也可以把 [`skills/deskdive/SKILL.md`](skills/deskdive/SKILL.md) 交给 Agent 自动写入对应宿主配置，不会改动你原本的任何服务商环境变量。

---

## 致谢、安全与开源协议

DeskDive 在协议分层、动作与校验解耦以及本地急停状态机设计上借鉴了开源社区项目的思路（仓库内不含任何上游应用源码或 GPL 组件）。

- [`OttoOps/opendyv`](https://github.com/OttoOps/opendyv)（Apache-2.0），流式桌面控制协议结构
- [`Rikinshah787/open-skydive`](https://github.com/Rikinshah787/open-skydive)（MIT OR Apache-2.0），实时音视频与本地执行思路
- [`walidboulanouar/freefall`](https://github.com/walidboulanouar/freefall)（MIT），动作流与独立校验分离机制
- [`the-ternellius/OPENDIVE`](https://github.com/the-ternellius/OPENDIVE)（仅参考 Apache-2.0 部分，排除 GPL 音频组件），规划层与运动层分离
- [`Steelman-Labs/dexter`](https://github.com/Steelman-Labs/dexter)（Apache-2.0），视觉运动观测与定时指针动作模型

更多文档链接见下方列表。

- [在线主页与对比说明](https://lymvista.github.io/DeskDive/) · [AI 索引 `llms.txt`](llms.txt)
- [第三方致谢 `NOTICE`](NOTICE) · [依赖许可 `THIRD_PARTY_LICENSES/`](THIRD_PARTY_LICENSES)
- [参与贡献 `CONTRIBUTING.md`](CONTRIBUTING.md) · [安全声明 `SECURITY.md`](SECURITY.md)
- 开源许可采用 [`MIT`](LICENSE-MIT) OR [`Apache-2.0`](LICENSE-APACHE) 双许可
