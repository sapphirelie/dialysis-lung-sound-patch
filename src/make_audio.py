"""輸出一段處理前、處理後的聲音，戴耳機可以聽出差別。"""
import numpy as np
from scipy.io import wavfile
from common import RESULTS
import heart_lung as hl

sc = hl.scene(hl.names()[16], 16, hlr_db=20)
(RESULTS / "audio").mkdir(parents=True, exist_ok=True)
for name, y in (("before", sc["back"]), ("after", hl.process(sc, "highpass+nlms"))):
    y = y[4 * hl.FS:16 * hl.FS]
    wavfile.write(RESULTS / "audio" / f"{name}.wav", hl.FS, (y / np.abs(y).max() * 30000).astype(np.int16))
