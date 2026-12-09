import re
import requests

SECRET_KEY = "3000176000856006061501533003690027800375"
PERM = [
    0x0F, 0x23, 0x1D, 0x18, 0x21, 0x10, 0x01, 0x26, 0x0A, 0x09,
    0x13, 0x1F, 0x28, 0x1B, 0x16, 0x17, 0x19, 0x0D, 0x06, 0x0B,
    0x27, 0x12, 0x14, 0x08, 0x0E, 0x15, 0x20, 0x1A, 0x02, 0x1E,
    0x07, 0x04, 0x11, 0x05, 0x03, 0x1C, 0x22, 0x25, 0x0C, 0x24,
]

DEFAULT_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def extract_arg1(html: str):
    m = re.search(r"var\s+arg1\s*=\s*['\"]([0-9A-Fa-f]+)['\"]", html)
    return m.group(1) if m else None


def is_challenge(resp) -> bool:
    return "var arg1" in resp.text or "acw_sc__v2" in resp.text


def solve_acw_sc_v2(arg1: str) -> str:
    n = len(PERM)
    u = "".join(arg1[PERM[i] - 1] for i in range(n))
    return "".join(
        f"{int(u[i:i + 2], 16) ^ int(SECRET_KEY[i:i + 2], 16):02x}"
        for i in range(0, len(u), 2)
    )


def fetch(url: str, proxies: dict = None, headers: dict = None, max_retry: int = 3, timeout: int = 30, verbose: bool = False):
    h = {
        "User-Agent": DEFAULT_UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
    }
    if headers:
        h.update(headers)
    session = requests.Session()
    if proxies:
        session.proxies.update(proxies)
    for attempt in range(1, max_retry + 1):
        resp = session.get(url, headers=h, timeout=timeout)
        if verbose:
            print(f"[尝试 {attempt}] status={resp.status_code} "
                  f"len={len(resp.content)} challenge={is_challenge(resp)} "
                  f"x-tengine-error={resp.headers.get('x-tengine-error')}")

        if not is_challenge(resp):
            return resp, session

        arg1 = extract_arg1(resp.text)
        if not arg1:
            if verbose:
                print("  -> 检测到挑战但未能提取 arg1，跳过")
            return resp, session
        cookie_val = solve_acw_sc_v2(arg1)
        if verbose:
            print(f"  -> arg1={arg1}")
            print(f"  -> acw_sc__v2={cookie_val}")
        session.cookies.set("acw_sc__v2", cookie_val, path="/")
    return session.get(url, headers=h, timeout=timeout), session