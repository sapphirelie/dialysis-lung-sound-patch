# 透析中連續肺音監測貼片：概念設計與模擬

血液透析時，病人的肺積水會不會惡化？透析機看得到血壓和超過濾率，看不到肺。
這個專案設計一對貼在前胸和背部的聲學貼片，每分鐘輸出一個濕囉音次數，和透析機每分鐘一筆的資料對齊。
目前完成的是 CAD 模型和四個模擬，**還沒有做出實體，也沒有病人資料**。

![CAD](results/fig_cad.png)

![系統架構](results/fig_system.png)

## 主要結果

| 問題 | 模擬結果 | 對設計的意義 |
|---|---|---|
| 貼片翹起、多了空氣層會怎樣？ | 300 μm 空氣層讓 650 Hz 多損失 18.6 dB，心音頻帶（20–100 Hz）只掉 1.4 dB | 不能用「聽得到心音」當作貼好的證據 |
| 雙通道能不能分開心音和囉音？ | 心音比呼吸音大 20 dB 時，陽性預測值由單通道的 18% 升到 82%，敏感度 53% | 單一囉音會漏，但每分鐘次數足以分開 16 段有囉音和 16 段沒囉音的合成錄音 |
| 上一列的結果穩不穩？ | 囉音寬度改成隨機後，陽性預測值 77%、敏感度 46%；囉音音量減半後只剩 51% 和 13% | 82% 是偏樂觀的條件；能不能收到微弱的囉音是最大的風險 |
| 病人晃動怎麼辦？ | 用 IMU 剔除晃動時段後，陽性預測值由 32% 回到 84% | 貼片裡要有 IMU |
| 警報會不會太多？ | 30 床、4 小時、每分鐘特異度 95%：每班約 210 次假警報（響過後 15 分鐘內不重複響）；改成 5 分鐘內 3 次才響剩約 5 次 | 若錯誤會連續發生，只能降到約 48 次，所以要先處理錯誤來源 |
| 聲學渦旋透鏡要印多準？ | 厚度誤差 5% 時，中心殘留聲壓中位數為原焦點的 6% | 重現 Heo et al. (2023) 的設計 |

![貼片模擬](results/fig_patch_simulation.png)

![聲學渦旋](results/fig_vortex.png)

聲音範例：[處理前](results/audio/before.wav)、[處理後](results/audio/after.wav)（建議戴耳機）。

## 怎麼跑

```bash
python -m venv .venv
.venv/Scripts/activate        # macOS／Linux：source .venv/bin/activate
pip install -r requirements.txt
python data/download.py       # 下載 24 段心音，約 3 MB
python src/run_all.py         # 重跑所有模擬並重畫圖
python cad/patch.py           # 重新產生 STEP／STL
python -m pytest -q           # 12 項檢查
```

圖上的中文字型會自動找系統裡的 Noto Sans TC 或微軟正黑體，也可以用環境變數 `CJK_FONT` 指定字型檔。

## 檔案

| 路徑 | 內容 |
|---|---|
| `src/coupling.py` | 模擬 1：組織、空氣層、PVDF 的一維聲波穿透 |
| `src/vortex.py` | 模擬 2：Rayleigh 積分計算四扇區透鏡的焦平面聲壓 |
| `src/heart_lung.py` | 模擬 3：NLMS 雙通道降噪、匹配濾波偵測、心音閘控與動作閘控 |
| `src/robustness.py` | 沿用模擬 3 的參數，改變囉音的形狀、音量和密度，並估計 95% 信賴區間 |
| `src/gap_effect.py` | 模擬 1 和 3 合併：空氣層對偵測敏感度的影響 |
| `src/alarm.py` | 模擬 4：由文獻數字反推聽診表現、每班假警報次數 |
| `cad/patch.py`、`cad/lens.py` | 參數化 CAD；`cad/out/` 有 STEP（Creo 可開）和 STL |
| `cad/render/` | 工程圖與架構圖的繪圖程式（three.js、SVG） |
| `results/` | 所有數字（JSON）、圖和聲音範例 |

## 限制

- 心音是真實錄音，**呼吸音和濕囉音是合成的**，兩者大小比例是假設值。真實病人的表現很可能更差。
- 模擬 3 的合成囉音和偵測樣板是同一種波形，而且每分鐘約 58 個，屬於偏樂觀的條件；放寬後的結果在 `results/robustness.json`。
- 24 段心音來自同一個資料庫，不同錄音可能來自同一位受試者。
- 心臟到背部的傳遞路徑是簡化的延遲加低通模型。
- 空氣層模擬是一維平面波，不含感測器共振，也不含病房噪音從縫隙進來的影響。
- 動作閘控假設 IMU 能正確認出所有晃動時段。
- 透鏡模擬不含 PDMS 的衰減與界面反射。
- 濾波器設定和門檻只用前 8 段錄音決定，表中數字來自另外 16 段。

## 資料與參考

- 心音：PhysioNet/CinC Challenge 2016 training-a，Open Data Commons Attribution License v1.0。Liu et al., *Physiol. Meas.* 2016;37:2181–2213, [doi:10.1088/0967-3334/37/12/2181](https://doi.org/10.1088/0967-3334/37/12/2181)
- 聽診與肺部超音波：Sherman, *CJASN* 2016;11:1924–1926, [doi:10.2215/CJN.09140816](https://doi.org/10.2215/CJN.09140816)
- 已有的相近裝置：Sanchez-Perez et al., *Sensors* 2022;22:1130, [doi:10.3390/s22031130](https://doi.org/10.3390/s22031130)
- 聲學渦旋：Heo et al., *Int. J. Mech. Sci.* 2023;260:108635

程式、模型和圖由作者與 AI 助理（Claude）合作完成。程式碼採 MIT 授權。
