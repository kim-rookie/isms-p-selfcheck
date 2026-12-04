# -*- coding: utf-8 -*-
"""Windows exe 빌드:  python tools/build_exe.py   (pip install pyinstaller 필요)"""
import os
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent.parent
# site/ 폴더를 통째로 넣지 않는다. 로컬의 data.json(안내서 전체 내용)이 배포되면 안 된다.
BUNDLE = ("index.html", "data.public.json")

args = [str(ROOT / "run.py"), "--onefile", "--name", "isms-p-selfcheck", "--clean", "--noconfirm",
        "--distpath", str(ROOT / "dist"), "--workpath", str(ROOT / "build"), "--specpath", str(ROOT / "build")]
for name in BUNDLE:
    args += ["--add-data", str(ROOT / "site" / name) + os.pathsep + "site"]
PyInstaller.__main__.run(args)
