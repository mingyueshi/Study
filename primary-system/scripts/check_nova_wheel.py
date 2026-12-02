"""核对仓库中的 Nova wheel 和 pip 安装摘要，必要时从本地固定文件重装。"""

import argparse
import hashlib
from importlib.metadata import PackageNotFoundError, distribution
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote, urlsplit


def installed_matches(wheel, expected_digest):
    try:
        metadata = distribution("nova-django-admin-theme")
    except PackageNotFoundError:
        return False
    origin = json.loads(metadata.read_text("direct_url.json") or "{}")
    source = urlsplit(origin.get("url", ""))
    digest = origin.get("archive_info", {}).get("hashes", {}).get("sha256")
    # Docker installs under /build and runs under /app. Compare the local
    # filename and content digest, independent of the original working path.
    return (source.scheme == "file" and not source.netloc
            and Path(unquote(source.path)).name == wheel.name and digest == expected_digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    prefix = "nova-django-admin-theme @ "
    pin, = (line for line in (project / "requirements.txt").read_text().splitlines() if line.startswith(prefix))
    source = urlsplit(pin.removeprefix(prefix))
    relative = Path(unquote(source.path))
    expected = source.fragment.removeprefix("sha256=")
    if source.scheme != "file" or source.netloc or relative.parent != Path("vendor") or relative.suffix != ".whl":
        sys.exit("requirements.txt 必须固定 vendor/ 中的本地 Nova wheel。")
    wheel = project / relative
    if not wheel.is_file() or hashlib.sha256(wheel.read_bytes()).hexdigest() != expected:
        sys.exit("仓库中的 Nova wheel 缺失或 SHA-256 与 requirements.txt 不符。")

    if not installed_matches(wheel, expected):
        if args.repair:
            subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps",
                            "--force-reinstall", pin], cwd=project, check=True)
        if not args.repair or not installed_matches(wheel, expected):
            sys.exit("Nova 安装来源或摘要与固定 wheel 不符。使用 --repair 安装仓库版本。")
    print(f"Nova wheel 已核对：{wheel.name} SHA-256 {expected}")
