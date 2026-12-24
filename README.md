<img src="icons/icon-192.png" width="96" alt="掃描探針停在表面原子上方">

# 表面分析

表面分析期末複習 App：SIMS、SEM、STM、AFM、FTIR 的動畫、模擬器、題庫與閃卡。純靜態網頁，可安裝到主畫面，開過一次後離線也能用。

- 網站（開啟 GitHub Pages 後）：https://rayweng105-cmyk.github.io/surface-analysis/
- 內容、題庫、動畫都在 `index.html`。
- 簡答題的選擇題版在 `index.html` 的 `SM`（每小題第一個選項是正解，出題時才打亂）；新增簡答題時也要加上。
- 測驗的主題分類在 `index.html` 的 `TP`；新增題目或閃卡時要把 id 或名詞加進對應主題，才會被抽到並計入熟練度。
- 重要考點在 `index.html` 的 `KP`：星等由相關題目的出處（年度期末、作業）自動算出；加入新的考古題後，把題目 id 加進對應考點即可。
- 作答紀錄存在瀏覽器的 localStorage；登入後同步到 Firestore 的 `users/{uid}/apps/surface-analysis`，逐題以較新的為準合併。
- 登入用「分離程序」App 的 Firebase 專案（`separation-study`），帳號共用。`firestore.rules` 同時包含兩個 App 的規則，貼到 Firebase 主控台 Firestore → 規則。
- `sync.src.js` 是同步程式的原始碼，修改後重新打包（firebase@13.5.1）：
  `npx esbuild sync.src.js --bundle --format=esm --minify --target=es2020 --outfile=sync.bundle.js`
- `sw.js` 負責離線快取。只改 `index.html` 不用動它；更換其他檔案時把 `VERSION` 加 1。
- `fonts/noto-serif-tc-subset.woff2` 只包含目前頁面用到的字；新增內容若有新字，會以系統字型顯示。
- App 圖示由 `icons/render.py` 算圖產生。
- 本機預覽：`python3 -m http.server`，再開 http://localhost:8000/

KaTeX 採 MIT 授權，Literata 與 Noto Serif TC 採 OFL 授權，授權檔放在各自資料夾。
