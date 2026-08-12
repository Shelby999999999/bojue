#!/usr/bin/env python3
"""GIWA Sepolia safe testnet client.

This client intentionally does not bypass CAPTCHA, rotate proxies, scrape private
endpoints, auto-update code, or send funds to unknown addresses. It performs only
explicit calls to the public GIWA Sepolia contracts documented in the official
Playground and network documentation.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from eth_account import Account
from web3 import Web3
from web3.contract import Contract

ROOT = Path(__file__).resolve().parent
EXPLORER = "https://sepolia-explorer.giwa.io"
L2_CHAIN_ID = 91342
L1_CHAIN_ID = 11155111

# Official GIWA Sepolia endpoints and contracts.
L2_RPC_DEFAULT = "https://sepolia-rpc.giwa.io"
L1_RPC_DEFAULT = "https://ethereum-sepolia-rpc.publicnode.com"
GIWA_FAUCET_URL = "https://faucet.giwa.io/"
NODIT_FAUCET_URL = "https://faucet.lambda256.io/giwa-sepolia"
GIWA_FAUCET_EXTENSION = Web3.to_checksum_address("0x63CCe2b569A7bC35895ee24306c1512fefc06121")
VERIFIED_TOKEN_FAUCET = Web3.to_checksum_address("0xfe4b4F5f2f8843dC9Ca75E563f2f7eB0f44Ae83e")
VERIFIED_TOKEN = Web3.to_checksum_address("0xBCdB22f56642DE57624CfC2fBb9eE398cF3CA268")
DOJANG_SCROLL = Web3.to_checksum_address("0xd5077b67dcb56caC8b270C7788FC3E6ee03F17B9")
UP_ID_REGISTRY = Web3.to_checksum_address("0x091D00004f21eb2Fc30964A8a4995692d9b49628")
WETH9 = Web3.to_checksum_address("0x4200000000000000000000000000000000000006")
OPTIMISM_PORTAL = Web3.to_checksum_address("0x956962C34687A954e611A83619ABaA37Ce6bC78A")

DOJANG_ABI = [
    {"type": "function", "name": "attesterId", "inputs": [], "outputs": [{"type": "bytes32"}], "stateMutability": "view"},
    {"type": "function", "name": "fee", "inputs": [], "outputs": [{"type": "uint256"}], "stateMutability": "view"},
    {"type": "function", "name": "payAndIssueEAS", "inputs": [], "outputs": [{"name": "uid", "type": "bytes32"}], "stateMutability": "payable"},
    {"type": "function", "name": "revokeEAS", "inputs": [], "outputs": [], "stateMutability": "nonpayable"},
]
DOJANG_SCROLL_ABI = [
    {"type": "function", "name": "isVerified", "inputs": [{"name": "addr", "type": "address"}, {"name": "attesterId", "type": "bytes32"}], "outputs": [{"type": "bool"}], "stateMutability": "view"},
]
VERIFIED_TOKEN_FAUCET_ABI = [
    {"type": "function", "name": "claim", "inputs": [], "outputs": [], "stateMutability": "nonpayable"},
    {"type": "function", "name": "claimAmount", "inputs": [], "outputs": [{"type": "uint256"}], "stateMutability": "view"},
    {"type": "function", "name": "claimInterval", "inputs": [], "outputs": [{"type": "uint256"}], "stateMutability": "view"},
    {"type": "function", "name": "lastClaimedAt", "inputs": [{"type": "address"}], "outputs": [{"type": "uint256"}], "stateMutability": "view"},
]
ERC20_READ_ABI = [
    {"type": "function", "name": "balanceOf", "inputs": [{"type": "address"}], "outputs": [{"type": "uint256"}], "stateMutability": "view"},
    {"type": "function", "name": "symbol", "inputs": [], "outputs": [{"type": "string"}], "stateMutability": "view"},
    {"type": "function", "name": "decimals", "inputs": [], "outputs": [{"type": "uint8"}], "stateMutability": "view"},
]
UP_ID_ABI = [
    {"type": "function", "name": "hasActiveName", "inputs": [{"type": "address"}], "outputs": [{"type": "bool"}], "stateMutability": "view"},
    {"type": "function", "name": "isClaimable", "inputs": [{"name": "name", "type": "string"}], "outputs": [{"type": "bool"}], "stateMutability": "view"},
    {"type": "function", "name": "register", "inputs": [{"name": "name", "type": "string"}], "outputs": [], "stateMutability": "nonpayable"},
]
WETH_ABI = [
    {"type": "function", "name": "deposit", "inputs": [], "outputs": [], "stateMutability": "payable"},
    {"type": "function", "name": "withdraw", "inputs": [{"name": "wad", "type": "uint256"}], "outputs": [], "stateMutability": "nonpayable"},
    {"type": "function", "name": "balanceOf", "inputs": [{"name": "a", "type": "address"}], "outputs": [{"type": "uint256"}], "stateMutability": "view"},
]
PORTAL_ABI = [
    {
        "type": "function", "name": "depositTransaction",
        "inputs": [
            {"name": "_to", "type": "address"},
            {"name": "_value", "type": "uint256"},
            {"name": "_gasLimit", "type": "uint64"},
            {"name": "_isCreation", "type": "bool"},
            {"name": "_data", "type": "bytes"},
        ],
        "outputs": [], "stateMutability": "payable",
    }
]

LOG = logging.getLogger("giwa-client")


def env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def env_int(name: str, default: int, minimum: int = 0, maximum: int = 3600) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer") from exc
    if not minimum <= parsed <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return parsed


def env_decimal(name: str, default: str, minimum: str = "0") -> Decimal:
    value = os.getenv(name, default)
    try:
        parsed = Decimal(value)
        if parsed < Decimal(minimum):
            raise ValueError
        return parsed
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"{name} must be a decimal number >= {minimum}") from exc


def explorer_tx(tx_hash: str) -> str:
    return f"{EXPLORER}/tx/{tx_hash}"


def explorer_address(address: str) -> str:
    return f"{EXPLORER}/address/{address}"


def parse_private_key(raw: str) -> str:
    key = raw.strip()
    if key.startswith("0x"):
        key = key[2:]
    if not re.fullmatch(r"[0-9a-fA-F]{64}", key):
        raise ValueError("PRIVATE_KEY must contain exactly 32 bytes in hexadecimal")
    return "0x" + key


def make_provider(url: str, proxy: str | None) -> Web3:
    request_kwargs: dict[str, Any] = {"timeout": 30}
    if proxy:
        # One explicitly configured proxy only. The client never rotates proxies.
        request_kwargs["proxies"] = {"http": proxy, "https": proxy}
    w3 = Web3(Web3.HTTPProvider(url, request_kwargs=request_kwargs))
    if not w3.is_connected():
        raise ConnectionError(f"RPC connection failed: {url}")
    return w3


@dataclass
class TxResult:
    tx_hash: str
    receipt: Any


class ChainClient:
    def __init__(self, account: Any, l2: Web3, l1: Web3 | None, dry_run: bool = False):
        self.account = account
        self.l2 = l2
        self.l1 = l1
        self.dry_run = dry_run
        self.delay = env_int("ACTION_DELAY_SECONDS", 5, 0, 3600)
        self.max_dojang_fee = self.l2.to_wei(env_decimal("MAX_DOJANG_FEE_ETH", "0.001"), "ether")
        self.gas_multiplier = Decimal(os.getenv("GAS_MULTIPLIER", "1.20"))
        if not Decimal("1") <= self.gas_multiplier <= Decimal("2"):
            raise ValueError("GAS_MULTIPLIER must be between 1.0 and 2.0")

    def pause(self, reason: str) -> None:
        if self.delay:
            LOG.info("等待 %s 秒：%s", self.delay, reason)
            time.sleep(self.delay)

    def fee_fields(self, w3: Web3) -> dict[str, int]:
        latest = w3.eth.get_block("latest")
        base_fee = latest.get("baseFeePerGas")
        if base_fee is not None:
            try:
                priority = int(w3.eth.max_priority_fee)
            except Exception:
                priority = w3.to_wei(0.001, "gwei")
            priority = max(priority, 1)
            return {"maxPriorityFeePerGas": priority, "maxFeePerGas": int(base_fee) * 2 + priority}
        return {"gasPrice": int(w3.eth.gas_price * 1.20)}

    def send_built(self, w3: Web3, tx: dict[str, Any], label: str) -> Optional[TxResult]:
        tx.setdefault("from", self.account.address)
        tx.setdefault("chainId", w3.eth.chain_id)
        tx.setdefault("nonce", w3.eth.get_transaction_count(self.account.address, "pending"))
        for fee_key in ("gasPrice", "maxFeePerGas", "maxPriorityFeePerGas"):
            tx.pop(fee_key, None)
        tx.update(self.fee_fields(w3))
        if "gas" not in tx:
            estimate = w3.eth.estimate_gas(tx)
            tx["gas"] = max(21000, int(Decimal(estimate) * self.gas_multiplier))
        destination = tx.get("to", "<contract creation>")
        LOG.info("%s | to=%s | value=%s wei | gas=%s", label, destination, tx.get("value", 0), tx["gas"])
        if self.dry_run:
            LOG.warning("%s | DRY_RUN=1，未签名、未广播", label)
            return None
        signed = self.account.sign_transaction(tx)
        tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
        hex_hash = tx_hash.hex()
        LOG.info("%s | 已广播: %s", label, explorer_tx(hex_hash))
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=300)
        if int(receipt.status) != 1:
            raise RuntimeError(f"{label} reverted: {hex_hash}")
        LOG.info("%s | 成功", label)
        return TxResult(hex_hash, receipt)

    def send_function(self, w3: Web3, function: Any, label: str, value: int = 0) -> Optional[TxResult]:
        tx = function.build_transaction({"from": self.account.address, "value": value})
        return self.send_built(w3, tx, label)

    def contract(self, w3: Web3, address: str, abi: list[dict[str, Any]]) -> Contract:
        return w3.eth.contract(address=Web3.to_checksum_address(address), abi=abi)

    def check(self) -> None:
        l2_chain = self.l2.eth.chain_id
        if l2_chain != L2_CHAIN_ID:
            raise RuntimeError(f"L2 chain ID mismatch: expected {L2_CHAIN_ID}, got {l2_chain}")
        balance = self.l2.eth.get_balance(self.account.address)
        LOG.info("钱包: %s", self.account.address)
        LOG.info("L2 余额: %s ETH", self.l2.from_wei(balance, "ether"))
        LOG.info("Explorer: %s", explorer_address(self.account.address))
        LOG.info("官方 ETH 领水：%s", GIWA_FAUCET_URL)
        LOG.info("备用 ETH 领水：%s", NODIT_FAUCET_URL)
        LOG.info("领水页面可能要求浏览器人机验证；本客户端不会绕过它。")

    def issue_dojang(self) -> Optional[TxResult]:
        extension = self.contract(self.l2, GIWA_FAUCET_EXTENSION, DOJANG_ABI)
        fee = int(extension.functions.fee().call())
        attester = extension.functions.attesterId().call()
        verified = self.contract(self.l2, DOJANG_SCROLL, DOJANG_SCROLL_ABI).functions.isVerified(self.account.address, attester).call()
        if verified:
            LOG.info("Issue Dojang | 已经存在有效 Dojang，跳过")
            return None
        if fee > self.max_dojang_fee:
            LOG.warning("Issue Dojang | 官方费用 %s ETH 超过安全上限 %s ETH，跳过", self.l2.from_wei(fee, "ether"), self.l2.from_wei(self.max_dojang_fee, "ether"))
            return None
        LOG.info("Issue Dojang | fee=%s ETH", self.l2.from_wei(fee, "ether"))
        return self.send_function(self.l2, extension.functions.payAndIssueEAS(), "Issue Dojang", value=fee)

    def claim_verified_token(self) -> Optional[TxResult]:
        faucet = self.contract(self.l2, VERIFIED_TOKEN_FAUCET, VERIFIED_TOKEN_FAUCET_ABI)
        now = int(time.time())
        amount = int(faucet.functions.claimAmount().call())
        interval = int(faucet.functions.claimInterval().call())
        last = int(faucet.functions.lastClaimedAt(self.account.address).call())
        if last and now < last + interval:
            wait_for = last + interval - now
            LOG.info("Claim VerifiedToken | 尚未到领取时间，还需约 %s 秒，跳过", wait_for)
            return None
        LOG.info("Claim VerifiedToken | amount=%s base units", amount)
        result = self.send_function(self.l2, faucet.functions.claim(), "Claim VerifiedToken")
        if result:
            token = self.contract(self.l2, VERIFIED_TOKEN, ERC20_READ_ABI)
            decimals = int(token.functions.decimals().call())
            balance = int(token.functions.balanceOf(self.account.address).call())
            LOG.info("VerifiedToken 余额: %s %s", Decimal(balance) / (Decimal(10) ** decimals), token.functions.symbol().call())
        return result

    def issue_up_id(self) -> Optional[TxResult]:
        registry = self.contract(self.l2, UP_ID_REGISTRY, UP_ID_ABI)
        if registry.functions.hasActiveName(self.account.address).call():
            LOG.info("Issue UP ID | 当前钱包已有 active UP ID，跳过")
            return None
        configured = os.getenv("UP_ID_NAME", "").strip().lower()
        name = configured or f"giwa{self.account.address[-8:].lower()}"
        if not re.fullmatch(r"[a-z0-9-]{3,32}", name):
            raise ValueError("UP_ID_NAME must match [a-z0-9-]{3,32}")
        if not registry.functions.isClaimable(name).call():
            LOG.warning("Issue UP ID | 名称 %r 不可用；请在 .env 中更换 UP_ID_NAME，跳过", name)
            return None
        LOG.info("Issue UP ID | name=%s", name)
        return self.send_function(self.l2, registry.functions.register(name), "Issue UP ID")

    def deploy_artifact(self, filename: str, constructor_args: tuple[Any, ...], label: str) -> Optional[str]:
        artifact_path = ROOT / "artifacts" / filename
        if not artifact_path.exists():
            raise FileNotFoundError(f"missing artifact: {artifact_path}")
        artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
        factory = self.l2.eth.contract(abi=artifact["abi"], bytecode=artifact["bytecode"])
        tx = factory.constructor(*constructor_args).build_transaction({"from": self.account.address})
        result = self.send_built(self.l2, tx, label)
        if result is None:
            return None
        address = result.receipt.contractAddress
        if not address:
            raise RuntimeError(f"{label} receipt has no contractAddress")
        address = Web3.to_checksum_address(address)
        LOG.info("%s | 合约地址: %s", label, explorer_address(address))
        return address

    def deploy_token(self) -> Optional[str]:
        supply_tokens = env_decimal("TOKEN_INITIAL_SUPPLY", "1000000", "1")
        supply = int(supply_tokens * (Decimal(10) ** 18))
        return self.deploy_artifact("GiwaTestToken.json", (supply,), "Deploy transparent ERC20")

    def deploy_nft(self) -> Optional[str]:
        address = self.deploy_artifact("GiwaTestNFT.json", (), "Deploy transparent ERC721")
        if not address:
            return None
        artifact = json.loads((ROOT / "artifacts" / "GiwaTestNFT.json").read_text(encoding="utf-8"))
        nft = self.l2.eth.contract(address=address, abi=artifact["abi"])
        self.send_function(self.l2, nft.functions.mint(self.account.address), "Mint one test NFT")
        return address

    def wrap_unwrap_once(self) -> None:
        """Optional explicit WETH interaction; disabled by default."""
        weth = self.contract(self.l2, WETH9, WETH_ABI)
        amount = self.l2.to_wei(env_decimal("WETH_AMOUNT_ETH", "0.0001"), "ether")
        balance = self.l2.eth.get_balance(self.account.address)
        if balance <= amount:
            LOG.warning("WETH cycle | L2 ETH 不足，跳过")
            return
        self.send_function(self.l2, weth.functions.deposit(), "Wrap ETH to WETH", value=amount)
        self.pause("WETH wrap 后观察")
        self.send_function(self.l2, weth.functions.withdraw(amount), "Unwrap WETH to ETH")

    def bridge_l1_to_l2(self) -> Optional[TxResult]:
        if self.l1 is None:
            raise RuntimeError("L1 RPC is not available")
        if self.l1.eth.chain_id != L1_CHAIN_ID:
            raise RuntimeError(f"L1 chain ID mismatch: expected {L1_CHAIN_ID}, got {self.l1.eth.chain_id}")
        amount_eth = env_decimal("BRIDGE_AMOUNT_ETH", "0.0005", "0.000001")
        amount = self.l1.to_wei(amount_eth, "ether")
        l1_balance = self.l1.eth.get_balance(self.account.address)
        l1_reserve = self.l1.to_wei(env_decimal("L1_GAS_RESERVE_ETH", "0.0005"), "ether")
        if l1_balance < amount + l1_reserve:
            LOG.warning("Bridge L1->L2 | L1 余额不足；需保留 %s ETH gas，跳过", self.l1.from_wei(l1_reserve, "ether"))
            return None
        portal = self.contract(self.l1, OPTIMISM_PORTAL, PORTAL_ABI)
        tx = portal.functions.depositTransaction(self.account.address, amount, 200000, False, b"").build_transaction({"from": self.account.address, "value": amount})
        result = self.send_built(self.l1, tx, "Bridge L1 Sepolia -> GIWA Sepolia")
        if result:
            before = self.l2.eth.get_balance(self.account.address)
            deadline = time.time() + env_int("L2_DEPOSIT_WAIT_SECONDS", 180, 0, 1800)
            while not self.dry_run and time.time() < deadline:
                time.sleep(10)
                after = self.l2.eth.get_balance(self.account.address)
                if after >= before + amount:
                    LOG.info("Bridge L1->L2 | L2 余额已增加，到账确认")
                    break
            else:
                LOG.info("Bridge L1->L2 | L1 已确认；L2 可能仍需等待，稍后在 Explorer 查看")
        return result


def load_client(dry_run: bool) -> ChainClient:
    load_dotenv(ROOT / ".env")
    raw_key = os.getenv("PRIVATE_KEY", "").strip()
    if not raw_key:
        raise ValueError("请在 .env 配置 PRIVATE_KEY")
    account = Account.from_key(parse_private_key(raw_key))
    l2_url = os.getenv("L2_RPC", L2_RPC_DEFAULT).strip()
    l1_url = os.getenv("L1_RPC", L1_RPC_DEFAULT).strip()
    proxy = os.getenv("RPC_PROXY", "").strip() or None
    l2 = make_provider(l2_url, proxy)
    l1 = make_provider(l1_url, proxy) if env_bool("RUN_BRIDGE", False) else None
    return ChainClient(account, l2, l1, dry_run=dry_run)


def run(client: ChainClient) -> None:
    client.check()

    def step(label: str, fn: Any) -> None:
        try:
            fn()
        except Exception as exc:
            LOG.error("%s 失败：%s；后续步骤继续，但不会隐藏该错误", label, exc)

    if env_bool("RUN_BRIDGE", False):
        step("Bridge L1->L2", client.bridge_l1_to_l2)
        client.pause("桥接步骤结束")
    if env_bool("RUN_PLAYGROUND_TASKS", True):
        step("Issue Dojang", client.issue_dojang)
        client.pause("Issue Dojang 结束")
        step("Claim VerifiedToken", client.claim_verified_token)
        client.pause("Claim VerifiedToken 结束")
        step("Issue UP ID", client.issue_up_id)
        client.pause("Issue UP ID 结束")
    if env_bool("DEPLOY_TOKEN", True):
        step("Deploy ERC20", client.deploy_token)
        client.pause("ERC20 部署结束")
    if env_bool("DEPLOY_NFT", True):
        step("Deploy ERC721", client.deploy_nft)
        client.pause("ERC721 部署和 mint 结束")
    if env_bool("RUN_WETH_CYCLE", False):
        step("WETH cycle", client.wrap_unwrap_once)
    LOG.info("全部启用步骤执行完毕。脚本不会自动永久循环；再次运行前请先检查余额和任务状态。")


def main() -> int:
    parser = argparse.ArgumentParser(description="GIWA Sepolia safe testnet client")
    parser.add_argument("--dry-run", action="store_true", help="只连接 RPC、估算调用，不签名和广播交易")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    try:
        client = load_client(args.dry_run or env_bool("DRY_RUN", False))
        run(client)
        return 0
    except KeyboardInterrupt:
        LOG.warning("用户中断")
        return 130
    except Exception as exc:
        LOG.error("执行失败：%s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
