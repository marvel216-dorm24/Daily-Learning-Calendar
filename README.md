# 每日學習日曆｜Daily Learning Calendar

獨立於 ChatGPT Sites 的靜態、三語學習日曆。網站正面完整保留原版面。紀錄存於 `archive/editions/`；`data/editions/` 是 GitHub Pages 可讀取版本；`assets/photos/` 存放可確認授權的圖片；`AGENTS.md` 是長期編輯制度。

## 本機瀏覽

```sh
python3 -m http.server 8000
```
開啟 `http://localhost:8000`。網站使用相對路徑從 `data/index.json` 讀取已發布日期；不呼叫 ChatGPT Sites 的資料 API，不須登入 ChatGPT。

## 發布

1. 將本儲存庫推送到自己的 GitHub 帳號（獨立於其他網站）。
2. Pages 設定選 Deploy from a branch，main / (root)，或使用 GitHub Actions 部署（依帳號設定）。
3. 有新報刊時，按 `AGENTS.md` 完成核實，新增對應的報刊 JSON 與合法照片；執行 `python scripts/build_site.py` 與 `python scripts/check_site.py`，提交新舊資料及索引。

GitHub Actions 驗證資料完整性，不會自行蒐集新聞、重寫內容或使用付費AI。若停止使用 ChatGPT，現有報刊仍可閱讀；需另安排可信來源研究及稿件更新流程。若要自動產生每日新聞，須另行配置外部研究／AI服務（可能有費用）及人為核驗。

所有照片保留原始來源及授權；個別照片依其附帶授權使用。本教育網站採非商業用途。未確認合法複製或未成功下載的影像僅連結／保留原本確認可重用的外部來源，不宣稱已本地存檔。請勿把各圖片一概視為同一授權。
