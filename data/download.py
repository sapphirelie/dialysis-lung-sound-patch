"""下載 24 段正常心音（PhysioNet/CinC Challenge 2016, training-a；Open Data Commons Attribution License v1.0）。"""
from pathlib import Path
from urllib.request import urlopen

IDS = """a0007 a0009 a0011 a0012 a0016 a0019 a0025 a0027 a0028 a0029 a0032 a0035 a0038 a0049 a0050 a0053
a0055 a0068 a0069 a0070 a0071 a0080 a0081 a0085""".split()
BASE = "https://physionet-open.s3.amazonaws.com/challenge-2016/1.0.0/training-a/"

if __name__ == "__main__":
    here = Path(__file__).parent
    for i in IDS:
        f = here / f"{i}.wav"
        if not f.exists():
            f.write_bytes(urlopen(BASE + f.name, timeout=60).read())
        print(f.name, f.stat().st_size)
