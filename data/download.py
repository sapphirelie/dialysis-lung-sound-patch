"""下載 24 段正常心音（PhysioNet/CinC Challenge 2016, training-a；Open Data Commons Attribution License v1.0）。"""
from pathlib import Path
from urllib.request import urlopen

# 每位受試者有好幾段相鄰的錄音（不同聽診位置）。原始檔名 C＿S＿ 是「光碟、軌號」，
# 這裡依檔名順序挑選，長度要超過 28.5 秒，同一張光碟的軌號至少相隔 5，避免同一個人同時出現在調整集和測試集。
IDS = """a0007 a0009 a0012 a0016 a0019 a0025 a0029 a0032 a0035 a0038 a0049 a0050
a0068 a0069 a0080 a0086 a0088 a0093 a0105 a0127 a0129 a0227 a0285 a0294""".split()
BASE = "https://physionet-open.s3.amazonaws.com/challenge-2016/1.0.0/training-a/"

if __name__ == "__main__":
    here = Path(__file__).parent
    for i in IDS:
        f = here / f"{i}.wav"
        if not f.exists():
            f.write_bytes(urlopen(BASE + f.name, timeout=60).read())
        print(f.name, f.stat().st_size)
