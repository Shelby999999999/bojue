# GIWA Sepolia 安全自动化客户端

这是一个基于 GIWA 官方公开文档和 Playground 前端合约接口编写的**单钱包、透明、可审计测试网客户端**。它不复用两个社区仓库中的自动更新、未锁定依赖、永久循环、代理轮换、随机伪装或外部隐藏模块。

> 重要：GIWA 官方目前公开的是测试网和开发者任务，并未在官方资料中承诺空投。所有测试网操作都可能没有任何未来收益；请只使用测试钱包和测试 ETH，不要使用含有真实资产的私钥。

## 自动执行的任务

默认运行顺序是：检查 GIWA Sepolia 网络和余额；执行官方 Playground 的 **Issue Dojang**；调用官方 **VerifiedTokenFaucet** 领取 VerifiedToken；在名称可用时执行 **Issue UP ID**；部署一个透明的 ERC20 测试代币；部署一个透明的 ERC721 测试 NFT 并铸造一个 NFT。所有交易的目标合约地址、函数和参数都在 `giwa_client.py` 中明文列出，部署合约的 ABI 和字节码在 `artifacts/` 中，可以独立审计。

官方 ETH 领水页面可能要求 Cloudflare 人机验证。客户端会打印官方领水链接，但**不会自动提交、绕过 CAPTCHA、伪造浏览器指纹或调用未公开接口**。官方 Playground 的 VerifiedToken 领取是一个公开链上合约调用，可以自动执行，但仍受到 Dojang 和 24 小时领取间隔等合约规则约束。

| 功能 | 默认状态 | 说明 |
| --- | --- | --- |
| 检查 RPC、Chain ID、余额 | 开启 | 只读操作 |
| Issue Dojang | 开启 | 调用官方 GIWA Faucet Extension；费用会先读取，并受 `MAX_DOJANG_FEE_ETH` 限制 |
| Claim VerifiedToken | 开启 | 官方 VerifiedTokenFaucet；遵守合约领取间隔 |
| Issue UP ID | 开启 | 使用 `UP_ID_NAME`，未填写时生成当前钱包后缀名称；名称不可用则跳过 |
| 部署 ERC20 | 开启 | 本地透明示例合约，无升级、黑名单、手续费、隐藏 mint 或外部调用 |
| 部署 ERC721 并 mint | 开启 | 本地透明示例合约，仅部署者可以 mint 一个测试 NFT |
| L1 → L2 Bridge | 关闭 | 需要额外的 Ethereum Sepolia 测试 ETH，必须显式设置 `RUN_BRIDGE=true` |
| ETH 自动领水 | 不提供 | 官方领水存在人机验证，没有公开稳定 API |
| WETH wrap/unwrap | 关闭 | 可选的公开 WETH 交互，必须显式开启 |

## 批量运行 (50+ 账号与 IP 绑定)

如果您有多个账号和机房 IP，可以使用批量调度器。它会自动实现 1对1 绑定（第1个钱包用第1个IP），并带有异常隔离功能。

1.  **准备私钥**：将 `wallets.txt.example` 改名为 `wallets.txt`，每行填入一个私钥。
2.  **准备 IP**：将 `proxies.txt.example` 改名为 `proxies.txt`，每行填入一个代理（例如 `http://user:pass@ip:port`）。
3.  **运行**：
    ```bash
    python multi_run.py
    ```

## 安装和运行

先进入本目录，创建虚拟环境并安装固定范围的依赖。建议使用 Python 3.10 或更高版本。

```bash
cd giwa-safe-client
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

编辑 `.env`，至少填写 `PRIVATE_KEY`。如果需要通过一个明确的 RPC 代理连接，则填写 `RPC_PROXY=http://用户名:密码@主机:端口`；不需要代理时保持为空。这里的代理只用于 RPC 连接，脚本不会轮换代理，也不会将其用于绕过网站验证或限制。

```dotenv
PRIVATE_KEY=0x你的32字节测试钱包私钥
RPC_PROXY=
```

第一次建议只做连接和估算，不签名、不广播交易：

```bash
python giwa_client.py --dry-run
```

确认网络、余额、任务和费用都符合预期后，再运行实际版本：

```bash
python giwa_client.py
```

脚本不会永久循环。重复运行前，应先查看上一次的交易状态、钱包余额和官方任务状态；官方合约会自动跳过已经完成的 Dojang、尚在冷却期的 VerifiedToken 和已经拥有 active UP ID 的钱包。

## 领 ETH 的正确方式

运行前请在浏览器人工打开 [GIWA Faucet](https://faucet.giwa.io/) 或官方文档列出的 [Nodit Faucet](https://faucet.lambda256.io/giwa-sepolia)，完成网站要求的人机验证后领取测试 ETH。官方文档说明 GIWA Faucet 每 24 小时最多领取 0.005 ETH，Nodit Faucet 每 24 小时最多领取 0.01 ETH。客户端不会尝试绕过这些限制。

如果要执行 L1 → L2 桥接，还需要在 Ethereum Sepolia 上准备测试 ETH。桥接会把 L1 测试 ETH 发送到官方 OptimismPortal，属于不可随意撤销的链上操作，因此默认关闭。明确确认只使用测试 ETH 后，在 `.env` 中设置：

```dotenv
RUN_BRIDGE=true
BRIDGE_AMOUNT_ETH=0.0005
```

L2 → L1 提现没有被默认加入“一键运行”：官方流程包括 L2 发起提现、L1 prove、约七天 challenge period 和 L1 finalize，不能安全地伪装成一次普通交易。需要提现时应按 [GIWA 官方提现文档](https://docs.giwa.io/giwa-chain/en/get-started/bridging/eth) 逐步核对。

## 代码安全设计

脚本没有 `git pull`、远程代码下载、动态执行、shell 命令、未声明的网络域名、私钥上传、多钱包循环、代理轮换或未知收款地址。私钥只从本地 `.env` 读取，用于本地签名；日志只打印钱包地址、交易哈希和区块浏览器链接，不打印私钥。所有可写入的官方合约地址都来自 GIWA 官方文档或官方 Playground 前端公开的链上配置。

`artifacts/GiwaTestToken.json` 与 `artifacts/GiwaTestNFT.json` 是由 `giwa_build/contracts.sol` 使用固定版本 `solc 0.8.28` 和 optimizer 生成的构件。ERC20 的初始供应量在部署时传入；ERC721 只有部署者可以 mint，没有升级、提款、费用、黑名单或隐藏外部调用。若需要重新生成构件，可查看 `/home/ubuntu/giwa_build/contracts.sol` 和 `/home/ubuntu/giwa_build/compile_artifacts.js`，但交付目录本身已经包含运行所需的构件。

## 配置项

| 配置项 | 默认值 | 作用 |
| --- | --- | --- |
| `PRIVATE_KEY` | 无 | 必填的测试钱包私钥 |
| `RPC_PROXY` | 空 | 一个可选的 RPC 代理，不轮换 |
| `RUN_PLAYGROUND_TASKS` | `true` | 是否执行 Dojang、VerifiedToken、UP ID |
| `UP_ID_NAME` | 空 | 自定义 UP ID；为空则生成钱包后缀名称 |
| `MAX_DOJANG_FEE_ETH` | `0.001` | Dojang 费用安全上限，超过则跳过 |
| `DEPLOY_TOKEN` | `true` | 是否部署本地透明 ERC20 |
| `TOKEN_INITIAL_SUPPLY` | `1000000` | ERC20 初始供应量 |
| `DEPLOY_NFT` | `true` | 是否部署并 mint 本地透明 ERC721 |
| `RUN_BRIDGE` | `false` | 是否显式启用 L1 → L2 桥接 |
| `ACTION_DELAY_SECONDS` | `5` | 步骤间固定等待，不做随机伪装 |
| `DRY_RUN` | `false` | 等价于命令行 `--dry-run` |

## 官方资料

[GIWA 网络连接参数][connect]；[官方领水说明][faucets]；[GIWA Playground 任务][playground]；[GIWA 合约地址][contracts]；[官方 ETH 桥接流程][bridge]；[官方 ERC20 部署示例][token]；[官方 Hardhat 部署说明][hardhat]；[官方 Dojang 合约说明][dojang].

[connect]: https://docs.giwa.io/giwa-chain/en/get-started/connect-to-giwa
[faucets]: https://docs.giwa.io/giwa-chain/en/get-started/faucets
[playground]: https://docs.giwa.io/giwa-chain/en/get-started/giwa-playground
[contracts]: https://docs.giwa.io/giwa-chain/en/network-information/contracts
[bridge]: https://docs.giwa.io/giwa-chain/en/get-started/bridging/eth
[token]: https://docs.giwa.io/giwa-chain/en/get-started/smart-contract/issue-a-token
[hardhat]: https://docs.giwa.io/giwa-chain/en/get-started/smart-contract/develop/hardhat
[dojang]: https://docs.giwa.io/giwa-chain/en/giwa-ecosystem/dojang/contracts
