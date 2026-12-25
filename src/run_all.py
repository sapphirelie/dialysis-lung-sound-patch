"""依序跑完所有模擬並重畫圖。4 核心電腦約 5 分鐘，其中降噪模擬佔最久。"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
for script in ("coupling", "vortex", "alarm", "heart_lung", "robustness", "gap_effect", "figures"):
    print("==", script, flush=True)
    subprocess.run([sys.executable, f"{script}.py"], cwd=HERE, check=True)
