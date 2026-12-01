"""核对 pip 安装记录；本地初始化可修复旧的同版本主题。"""

import argparse
from importlib.metadata import PackageNotFoundError, distribution
import json
from pathlib import Path
import subprocess
import sys


def installed_wheel():
    try:
        metadata = distribution("nova-django-admin-theme")
    except PackageNotFoundError:
        return None
    origin = json.loads(metadata.read_text("direct_url.json") or "{}")
    digest = origin.get("archive_info", {}).get("hashes", {}).get("sha256")
    if digest:
        return f"{origin['url']}#sha256={digest}"
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    requirements = Path(__file__).resolve().parents[1] / "requirements.txt"
    prefix = "nova-django-admin-theme @ "
    pin, = (line for line in requirements.read_text().splitlines() if line.startswith(prefix))
    expected = pin.removeprefix(prefix)
    if args.repair and installed_wheel() != expected:
        subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps", "--force-reinstall", pin], check=True)
    if installed_wheel() != expected:
        sys.exit("Nova 安装来源或 SHA-256 与 requirements.txt 不符。运行 bootstrap.py 安装固定依赖。")
    print(f"Nova wheel 已核对：{expected}")
