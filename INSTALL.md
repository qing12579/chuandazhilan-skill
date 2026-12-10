# 真實性穿搭指南 Skill 3.0.1

離線可安裝、跨 Agent 通用的穿搭選購技能包。核心主張：**買家秀不等於真實，先審評價真偽，再做上身比對與決策。**

## 包內容

```
chuandazhilan-skill-3.0.1/
├── install.py                       安裝器（Python 3.8+，零第三方依賴）
├── install.bat                      Windows 雙擊入口
├── MANIFEST.sha256                  逐檔校驗清單
├── INSTALL.md                       本說明
├── README.md                        專案首頁
├── LICENSE                          MIT
├── docs/TECHNICAL.md                技術文檔（架構、閾值、構建與發布）
└── chuandazhilan-skill/
    ├── SKILL.md
    ├── agents/doubao.yaml, openai.yaml
    ├── references/                  6 份細則（淨化管道、審計信號、權重、模板、進化、跨 Agent 接入）
    ├── scripts/verify_ledger.py     台帳裁決器
    └── assets/evidence-ledger.template.json
```

## 安裝

Windows：

```
install.bat
```

或手動：

```
python install.py
python install.py --target "D:\Tools\chuandazhilan-skill"
```

macOS / Linux：

```
python3 install.py
python3 install.py --target ~/Tools/chuandazhilan-skill
```

預設安裝位置：Windows `D:\Tools\chuandazhilan-skill`，其他系統 `~/Tools/chuandazhilan-skill`。

目標已存在時預設**先備份再寫入**（改名為 `*.bak-時間戳`），不會直接蓋掉舊版。要強制覆蓋用 `--force`。

## 註冊給 Agent

不同 Agent 的技能目錄不同，指到自己的 user skills 目錄即可：

```
python install.py --skills-dir "<你的 agent workspace>/.user_skills"
```

裝好後重啟 Agent，或讓它重掃技能目錄。技能靠 `SKILL.md` 的 description 觸發，說「這件能買嗎」「幫我看評價真假」「買家秀是不是刷的」都會命中。

## 驗證

```
python install.py --verify-only
python chuandazhilan-skill\scripts\verify_ledger.py chuandazhilan-skill\assets\evidence-ledger.template.json
```

第一條校驗 11 個檔案雜湊；第二條應輸出「待驗證」決策，代表門禁邏輯正常。

## 卸載

刪除安裝目錄即可，技能不寫登錄檔、不安裝服務、不連外網。若要保留台帳記錄，先備份 `evidence-ledger*.json`。

## 相容性

- 需要：Python 3.8+（僅用標準庫）、任一能讀 Markdown 的 Agent。
- 不需要：網路、資料庫、影像模型。缺視覺能力時按 `references/agent-integration.md` 降級，審計不得跳過。

## 版本

3.0.1 —— 在 3.0.0（首次封裝）上補 MIT LICENSE 與 `docs/TECHNICAL.md` 技術文檔，無行為變更。後續依 `references/evolution-protocol.md` 走 E0—E7，patch 版本號寫入台帳 `skill_version`。
