"""Load the bundled SDK unless the selected DLL is missing."""

import struct


class DownloadError(Exception):
    """The Everything SDK could not be downloaded or unpacked."""


def get_architecture() -> int:
    return struct.calcsize("P") * 8


def download_sdk_dll(dll_dir: str) -> None:
    from io import BytesIO
    from pathlib import Path
    from urllib.request import urlopen
    from zipfile import ZipFile

    try:
        target = Path(dll_dir)
        target.mkdir(parents=True, exist_ok=True)
        with urlopen("https://www.voidtools.com/Everything-SDK.zip", timeout=30) as response:
            data = BytesIO(response.read())
        with ZipFile(data) as sdk:
            files = {Path(p).name: sdk.read(p) for p in sdk.namelist()
                     if Path(p).name in ("Everything32.dll", "Everything64.dll")}
        if not files:
            raise ValueError("SDK 中未找到 Everything DLL")
        for name, content in files.items():
            (target / name).write_bytes(content)
    except Exception as exc:
        raise DownloadError(f"下载或解压 SDK 失败: {exc}") from exc
