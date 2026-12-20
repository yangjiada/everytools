"""9867ab1, 1d46842, ad7d0e0. Build from an sdist in a clean directory."""

import re
import shutil
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest
from hypothesis import given, settings, strategies as st

import everytools

ROOT = Path(__file__).resolve().parents[1]
FILES = [p.relative_to(ROOT).as_posix() for p in (ROOT / "everytools").rglob("*")
         if p.suffix in (".py", ".dll")]


@pytest.fixture(scope="module")
def wheel(tmp_path_factory):
    work = tmp_path_factory.mktemp("build")
    for name in ("setup.py", "README.md", "LICENSE", "requirements.txt"):
        shutil.copy(ROOT / name, work)
    shutil.copytree(ROOT / "everytools", work / "everytools")
    command = [sys.executable, "setup.py", "-q"]
    subprocess.check_call(command + ["sdist", "--formats=zip"], cwd=work)
    source = work / f"everytools-{everytools.__version__}"
    with ZipFile(work / "dist" / (source.name + ".zip")) as archive:
        archive.extractall(work)
    subprocess.check_call(command + ["bdist_wheel"], cwd=source)
    with ZipFile(next((source / "dist").glob("*.whl"))) as archive:
        archive.extractall(work / "installed")
        yield archive


@given(st.sampled_from(FILES))
def test_package_data(wheel, filename):
    assert wheel.read(filename) == (ROOT / filename).read_bytes()


@settings(deadline=None)
@given(st.sampled_from(everytools.__all__))
def test_clean_import(wheel, symbol):
    code = f"import sys; sys.path.insert(0, 'installed'); from everytools import {symbol}"
    subprocess.check_call([sys.executable, "-I", "-S", "-c", code],
                          cwd=Path(wheel.filename).parents[2], timeout=15)


@given(st.booleans())
def test_metadata(wheel, packaged):
    meta = wheel.read(next(n for n in wheel.namelist() if n.endswith("/METADATA"))).decode()
    assert f"Version: {everytools.__version__}" in meta
    assert "Requires-Dist:" not in meta
    assert {"everytools/dll/Everything32.dll", "everytools/dll/Everything64.dll"} <= set(wheel.namelist())
    text = meta if packaged else (ROOT / "README.md").read_text(encoding="utf-8")
    assert re.findall(r"^pip install (\S+)", text, re.MULTILINE) == ["everytools"]
    assert "ererytools" not in text
