#!/usr/bin/env python3
"""Safely copy minimal Grok/x.ai session cookies JSON to macOS clipboard for GitHub Secret `X_SUBSCRIPTION_COOKIES_JSON`.

Never prints cookie values to stdout/stderr.
"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

DEFAULT_AUTH = Path("/Users/zouchenlong/Downloads/定价/x-subscription-prices/.private/auth.json")
COOKIE_DOMAINS = (".grok.com", "grok.com", ".x.ai", "x.ai", "accounts.x.ai", ".accounts.x.ai")


def main() -> int:
    auth_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_AUTH
    if not auth_path.is_file():
        print(f"未找到会话文件：{auth_path}", file=sys.stderr)
        return 1
    data = json.loads(auth_path.read_text(encoding="utf-8"))
    raw_cookies = data.get("cookies") if isinstance(data, dict) else data
    minimal = [
        {
            "name": c["name"],
            "value": c["value"],
            "domain": c["domain"],
            "path": c.get("path") or "/",
        }
        for c in (raw_cookies or [])
        if isinstance(c, dict)
        and isinstance(c.get("name"), str)
        and isinstance(c.get("value"), str)
        and c.get("domain") in COOKIE_DOMAINS
    ]
    if not minimal:
        print("会话文件中没有可用的 grok.com / x.ai Cookie。", file=sys.stderr)
        return 1
    payload = json.dumps({"cookies": minimal}, separators=(",", ":"), ensure_ascii=False)
    subprocess.run(["pbcopy"], input=payload.encode("utf-8"), check=True)
    print(f"已将 {len(minimal)} 条脱敏精简 Cookie（{len(payload)} 字节）复制到系统剪贴板，请直接粘贴至 GitHub Secret `X_SUBSCRIPTION_COOKIES_JSON`（终端未输出任何凭据内容）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
