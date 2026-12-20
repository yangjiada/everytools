import re
from pathlib import Path

from setuptools import find_packages, setup

ROOT = Path(__file__).resolve().parent


def get_version():
    source = (ROOT / "everytools" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r"""^__version__\s*=\s*["']([^"']+)""", source, re.M)[1]


setup(
    name="everytools",
    version=get_version(),
    packages=find_packages(include=["everytools", "everytools.*"]),
    package_data={"everytools": ["dll/*.dll"]},
    description="Python tools for Everything search engine",
    long_description=(ROOT / "README.md").read_text(encoding="utf-8"),
    long_description_content_type="text/markdown",
    url="https://github.com/yangjiada/everytools",
    author="Jan Yang",
    author_email="yang.jiada@foxmail.com",
    license="MIT",
    keywords="everything everytools windows file search sdk",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3",
        "Operating System :: Microsoft :: Windows",
        "Topic :: Utilities",
    ] + [f"Programming Language :: Python :: 3.{v}" for v in range(6, 11)],
    python_requires=">=3.6",
)
