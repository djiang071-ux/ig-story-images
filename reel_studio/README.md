# Reel 動畫產生器

每支 Reel 用不同的動畫版型、配色和原創配樂，並自動避開最近用過的組合。
**這裡只負責產生影片，不會發布到 IG。**

| 版型 | 動畫 | 適合 |
|---|---|---|
| `coaster` | 指數變成雲霄飛車軌道 | 市場脈動、一週回顧 |
| `journey` | 繪本散步，主角邊走邊長大，傘＝保障 | 保險知識、人生故事 |
| `jars` | 存錢罐、硬幣、被禮物吸走的錢 | 理財觀念、預算 |
| `phone` | 手機通知、對話、緊急煞車 | 防詐、問答、下週要注意 |
| `receipt` | 收據列印、揉掉、倒帶救回 | 理財知識、報稅、步驟 |

每種版型有 4 套配色（黑金、午夜藍、墨綠、酒紅，都是深色光暈質感）；配樂有 6 種曲風，速度、調性、和弦、旋律每支都重新產生。
配樂與音效全由 `lib/audio.js` 即時合成，沒有使用現成音檔。字型為 SIL OFL 授權。

## 安裝（一次就好）
需要 Node.js 18+ 與 ffmpeg。

    cd reel_studio
    npm install
    npx playwright install chromium

## 每日流程
1. 問這次該用哪個版型：`node make.js --next 保險知識`
2. 照 `content/<版型>.json` 的欄位，寫當天的內容檔（數字必須來自當天查證過的資料，保留 `disclaimer`）
3. 看分鏡總覽，確認字沒有被切到：`node make.js 今天.json --sheet out/sheet.png --n 24`
4. 產生影片：`node make.js 今天.json --out out/reel_YYYYMMDD.mp4`（會寫入 `history.json`）
5. 和舊片比對：`node check.js out/reel_YYYYMMDD.mp4 ..`，結束代碼 2 代表太像，**不要發布**

片長由文字量決定，不固定。文案每行建議 11 個字以內。
`journey` 的 `place` 可用 `city`、`home`、`hospital`；`receipt` 的 `fx` 可用 `scale`、`calendar`。
