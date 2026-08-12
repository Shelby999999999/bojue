#!/usr/bin/env python3
"""GIWA Batch Orchestrator.
Pairs wallets with proxies and executes the main client in sequence.
"""

import os
import random
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def load_list(filename: str) -> list[str]:
    path = ROOT / filename
    if not path.exists():
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip() and not line.startswith("#")]

def run_wallet(index: int, pk: str, proxy: str | None, total: int):
    print(f"\n{'='*60}")
    print(f"进度: [{index + 1}/{total}] | 正在启动钱包...")
    print(f"{'='*60}")
    
    # Prepare environment variables for this specific run
    env = os.environ.copy()
    env["PRIVATE_KEY"] = pk
    if proxy:
        env["RPC_PROXY"] = proxy
    
    # We use the same python interpreter as the current one
    cmd = [sys.executable, str(ROOT / "giwa_client.py")]
    
    try:
        # Run the main client and wait for it to finish
        result = subprocess.run(cmd, env=env, check=False)
        if result.returncode == 0:
            print(f"\n[OK] 钱包 {index + 1} 执行成功。")
        else:
            print(f"\n[ERROR] 钱包 {index + 1} 返回了错误代码: {result.returncode}")
    except Exception as e:
        print(f"\n[CRITICAL] 启动钱包 {index + 1} 失败: {e}")

def main():
    pks = load_list("wallets.txt")
    proxies = load_list("proxies.txt")
    
    if not pks:
        print("错误: wallets.txt 为空或不存在。请每行填入一个私钥。")
        return
    
    print(f"已加载 {len(pks)} 个钱包和 {len(proxies)} 个代理。")
    
    # Pairing logic: 1-to-1 if possible, otherwise rotate proxies
    for i, pk in enumerate(pks):
        proxy = proxies[i % len(proxies)] if proxies else None
        
        run_wallet(i, pk, proxy, len(pks))
        
        # Add a delay between accounts to avoid aggressive patterns
        if i < len(pks) - 1:
            delay = random.randint(60, 180) # 1 to 3 minutes
            print(f"\n等待 {delay} 秒后处理下一个钱包...")
            time.sleep(delay)

    print("\n所有钱包处理完毕。")

if __name__ == "__main__":
    main()
