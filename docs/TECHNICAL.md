# 真實性穿搭指南 · 技術文檔

本檔給「接手的人或 Agent」看。讀完這一頁，不需要重新閱讀整個對話，就能繼續維護、打包、發布與擴展。

- 技能目錄名：`chuandazhilan-skill`
- 顯示名：真實性穿搭指南
- 目前版本：3.0.1
- 倉庫：https://github.com/qing12579/chuandazhilan-skill
- 授權：MIT

## 1. 這個系統在解什麼問題

穿搭選購的失敗多半不是「找不到衣服」，而是把商家刷出來的好評當事實。本系統把判斷順序固定成：**先審評價真偽 → 再算證據權重 → 最後才做上身比對與決策**。任何跳過第一步的輸出都視為無效。

## 2. 架構：判斷與裁決分離

| 層 | 由誰做 | 產出 |
|---|---|---|
| 判斷層 | LLM 讀材料（文案、圖片、視頻、店鋪頁） | 每條證據的 `authenticity`、`independence`、`flags`、`treatment` |
| 裁決層 | `scripts/verify_ledger.py`（固定公式） | 有效權重、疑似刷單占比、獨立來源數、評分、門禁、`decision` |
| 表達層 | LLM 按模板寫 11 節報告 | 事實／推斷／建議分離的結論與補充請求 |

這樣設計的原因：不同 Agent（有無視覺、有無工具、有無記憶）讀材料的能力不同，但只要台帳欄位一致，裁決結果就一致。

## 3. 檔案職責

```
chuandazhilan-skill/
├── SKILL.md                        路由、14 條底線、七步主幹、評分卡、跨 Agent 接入
├── agents/doubao.yaml              豆包面板顯示名與默認提示
├── agents/openai.yaml              同構配置
├── references/purification-pipeline.md        L0—L7 每步做什麼、產出什麼
├── references/review-authenticity-audit.md    A/B/C/D 信號全集、0—1 評分算式、用詞紅線
├── references/evidence-and-weights.md         基礎權重、獨立性係數、上限、三個算例
├── references/scoring-decision-templates.md   評分細則、八道門禁、四套輸出模板
├── references/evolution-protocol.md           E0—E7、九項通過門檻、允許/禁止改動
├── references/agent-integration.md            能力矩陣、降級路徑、台帳 schema、分工交接
├── scripts/verify_ledger.py                   台帳裁決器（純標準庫）
└── assets/evidence-ledger.template.json       台帳範本（可直接跑）
```

包外層另有：`install.py`（安裝器）、`install.bat`（Windows 入口）、`INSTALL.md`、`LICENSE`、`README.md`、`docs/TECHNICAL.md`、`MANIFEST.sha256`（發行包專用）。

## 4. 關鍵公式與閾值（改動前先看這裡）

```
有效權重 = 基礎權重 × 評價真實性分 × 來源獨立性係數   → 再套上限
```

| 參數 | 值 | 位置 |
|---|---:|---|
| 未審計真實性分 | 0.30 | `verify_ledger.py` `DEFAULT_AUTH_UNAUDITED` |
| 未審計權重上限 | 0.50 | `CAP_UNAUDITED` |
| 疑似刷單／盜圖／AI 上限 | 0.10 | `CAP_SHILL`、`CAP_STOLEN`、`CAP_AI` |
| 店鋪 AI 賣點上限 | 0.20 | `CAP_MODEL_AI_COPY` |
| 可信真實性門檻 | 0.60 | `AUTH_TRUSTED` |
| 可信獨立性門檻 | 0.80 | `INDEPENDENCE_TRUSTED` |
| 疑似刷單占比紅線 | 40% | `SHILL_RATIO_LIMIT` |
| 最少獨立來源 | 2 | `MIN_INDEPENDENT_SOURCES` |
| 推薦／待驗證分界 | 80 / 60 | `RECOMMEND_SCORE`、`VERIFY_SCORE` |

七項評分滿分：店鋪真實性 15、評價真實性 15、AI 匹配真實性 15、人物匹配 20、圖片一致性 15、色彩 10、場景兼容 10。

門禁順序：三項真實性任何一項 <60% → 疑似刷單 ≥40% → 獨立來源 <2 → 真實證據僅來自未審計材料 → 評價類證據為 0。觸發後決策上限為「待驗證」，總分 <60 直接「放棄」。

## 5. 腳本用法

```bash
python3 scripts/verify_ledger.py assets/evidence-ledger.template.json
python3 scripts/verify_ledger.py ledger.json --json
```

輸出兩部分：逐條證據的乘積算式（含上限、剔除標記），以及評分、門禁清單、最終決策。範本跑出來應是「待驗證」，因為範本裡有 50% 疑似刷單且只有 1 個獨立來源——這是刻意留的負向樣本，別當成 bug。

## 6. 構建與發布流程（三步，可重複執行）

1. **改技能**：只動 `chuandazhilan-skill/` 內檔案。動到門檻或公式時，同步更新 `references/` 對應段落與 `SKILL.md` 的評分卡。
2. **重打包**：把技能目錄、`install.py`、`install.bat`、`INSTALL.md`、`LICENSE`、`README.md`、`docs/` 放進 `chuandazhilan-skill-<版本>/`，用 SHA-256 逐檔生成 `MANIFEST.sha256`（排除自身），再壓成 zip。
3. **發布**：推 GitHub（文本檔案）；發行包 zip 走雲端連結，因為 GitHub 連接器只能寫文本，不能上傳二進位。

驗證必做：

```bash
python install.py --verify-only
python chuandazhilan-skill/scripts/verify_ledger.py chuandazhilan-skill/assets/evidence-ledger.template.json
```

## 7. 版本規則

- `major`：新增模式、改變輸出契約。
- `minor`：新增審計信號、新增模板。
- `patch`：措辭、示例、權重 ≤5% 調整、打包與授權等非行為變更。

版本號要同步三處：`install.py` 的輸出字串、`INSTALL.md` 版本節、台帳範本 `skill_version`。

## 8. 變更記錄

| 版本 | 日期 | 內容 |
|---|---|---|
| 3.0.0 | 2026-12-10 | 首次封裝：SKILL.md、6 份 references、裁決腳本、台帳範本、安裝器 |
| 3.0.1 | 2026-12-10 | 補 MIT LICENSE；新增本技術文檔；README 補授權與文檔入口；無行為變更 |

## 9. 已知限制

- GitHub 連接器無建立 release／tag 的能力，標籤需在網頁手動建立。
- 二進位檔（zip）無法經連接器推送，只能走雲端連結。
- 無視覺能力的 Agent 只能做文本層審計，C 類（AI 生成／過度精修）只能標「未檢測」。
- 反向搜圖不可用時，全網重複圖無法判定，只能查店內重複。

## 10. 擴展指引

- 新增審計信號：改 `references/review-authenticity-audit.md` 的 A/B/C/D 清單，並在該檔「評分規則」補權重；`verify_ledger.py` 的 `flags` 若新增值，要同步 `CAP_*` 與剔除邏輯。
- 新增評分維度：同時改 `SCORE_MAX`、`references/scoring-decision-templates.md` 的評分細則、`SKILL.md` 的評分卡表，三處必須一致。
- 改門檻：屬 `major` 或 `minor`，必須走 `references/evolution-protocol.md` 的 E3 回歸與 E5 人工審批，不得直接改數字上線。
