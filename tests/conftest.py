# -*- coding: utf-8 -*-
"""让测试同时导入仓库根与 scripts/ 下的模块。"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(ROOT / "scripts")):
    if path not in sys.path:
        sys.path.insert(0, path)
