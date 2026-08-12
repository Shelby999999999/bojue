# GIWA Sepolia Safe Automation Suite (bojue)

[中文版](#中文介绍) | [English](#english-description)

---

<a name="中文介绍"></a>
## 中文介绍

**GIWA Sepolia Safe Automation Suite** 是一款专为 GIWA 测试网设计的全自动化交互工具。与市面上其他混淆加密、带有自动更新后门的脚本不同，本项目坚持**完全开源、透明、安全**的原则，所有逻辑均可审计。

### 🚀 核心功能
*   **官方任务全覆盖**：自动执行 Issue Dojang、领取 VerifiedToken、注册 UP ID 域名。
*   **高级交互**：支持自动从 L1 (Sepolia) 跨链至 L2 (GIWA)，自动部署透明 ERC20 代币及 ERC721 NFT 合约。
*   **批量调度系统**：支持 50+ 账号并发运行，实现 **1对1 钱包与 IP 绑定**，有效降低女巫风险。
*   **Windows 一键启动**：内置 `start.bat` 插件，自动处理路径、编码及依赖安装，小白也能轻松上手。
*   **极致安全**：私钥仅保留在本地，无远程代码下载，无隐藏外联，无 CAPTCHA 绕过（保护账号权重）。

### 🛠️ 快速开始
1.  **环境准备**：安装 Python 3.10+。
2.  **配置数据**：
    *   将 `wallets.txt.example` 改名为 `wallets.txt` 并填入私钥。
    *   将 `proxies.txt.example` 改名为 `proxies.txt` 并填入代理 IP。
    *   将 `env.example` 改名为 `.env` 并设置 `RUN_BRIDGE=true`。
3.  **运行**：双击 `start.bat` 即可开始。

---

<a name="english-description"></a>
## English Description

**GIWA Sepolia Safe Automation Suite** is a comprehensive, fully automated interaction tool designed for the GIWA Testnet. Unlike other scripts that use obfuscated code or include auto-update backdoors, this project adheres to the principles of **full transparency, open-source, and security**.

### 🚀 Key Features
*   **Official Task Coverage**: Automatically executes Issue Dojang, claims VerifiedToken, and registers UP ID domains.
*   **Advanced Interactions**: Supports automated L1 (Sepolia) to L2 (GIWA) bridging, and deployment of transparent ERC20 & ERC721 contracts.
*   **Batch Orchestration**: Supports 50+ accounts with **1-to-1 wallet-proxy binding** to minimize anti-sybil risks.
*   **One-Click Start**: Built-in `start.bat` for Windows users, handling paths, encoding, and dependency installation automatically.
*   **Security First**: Private keys stay local. No remote code execution, no hidden network calls, and no CAPTCHA bypassing (to preserve account reputation).

### 🛠️ Quick Start
1.  **Prerequisites**: Install Python 3.10+.
2.  **Configuration**:
    *   Rename `wallets.txt.example` to `wallets.txt` and add your private keys.
    *   Rename `proxies.txt.example` to `proxies.txt` and add your proxy IPs.
    *   Rename `env.example` to `.env` and set `RUN_BRIDGE=true`.
3.  **Run**: Double-click `start.bat` to begin.

---

### ⚠️ Disclaimer / 免责声明
本工具仅用于技术研究与测试网交互测试。使用自动化工具可能违反某些平台的服务条款或导致账号被标记。请务必使用测试钱包，切勿投入任何真实资产。

---
**Author**: Shelby (bojue)
**License**: MIT
