# 真實性穿搭指南 · chuandazhilan-skill

買家秀不等於真實。這個技能把「評價與曬圖真實性審計」放在所有判斷之前：先審真偽、再算權重、最後才做人物模型穿衣比對與決策。

適用場景：判斷某件衣服鞋包值不值得買、比對買家秀與模特圖、評估自己身材穿上的效果、篩掉疑似刷單／返現／盜圖／AI 生成的評價、建立可複用的選購證據台帳。

## 三條硬前提

1. 買家秀不等於真實——評論、曬圖、視頻、追評、差評都可能被刷單、返現、盜圖、模板化或 AI 生成汙染。
2. 未審計的評價類材料不能當真實證據，只能標「待驗證」。
3. 疑似刷單只能降權或剔除，不得由 AI 直接認定商家刷單。

## 四種模式

| 模式 | 用途 |
|---|---|
| `analyze` | 這件買不買、真假如何、上身怎樣 |
| `evolve` | 改進技能本身（漏判、誤推、規則補丁） |
| `review` | 比較兩個版本好壞 |
| `rollback` | 回到上一個安全版本 |

## 核心機制

- **有效權重** = 基礎權重 × 評價真實性分 × 來源獨立性係數，再套上限（未審計 ≤0.5、疑似刷單 ≤0.1）。
- **14 條不可進化底線**：不編造、不預設好評真實、不認定刷單、不放寬門禁。
- **評分卡 100 分 + 八道門禁**：任一真實性項低於 60%、疑似刷單占比 ≥40%、獨立來源 <2，直接降級為待驗證或放棄。
- **證據台帳 + `verify_ledger.py`**：判斷靠讀材料，裁決靠固定公式，不同 Agent 對同一份證據得同一個結論。

## 安裝

```bash
python install.py
python install.py --target "D:\Tools\chuandazhilan-skill"
python install.py --skills-dir "<agent workspace>/.user_skills"
```

Windows 可直接雙擊 `install.bat`。預設裝到 `D:\Tools\chuandazhilan-skill`（其他系統 `~/Tools/chuandazhilan-skill`）；目標已存在時先備份再寫入。

安裝後重啟或重掃 Agent 技能目錄，說「這件能買嗎」「買家秀是不是刷的」即可觸發。

## 目錄結構

```
.
├── install.py, install.bat       安裝器
├── INSTALL.md                    安裝與卸載說明
├── LICENSE                       MIT
├── docs/TECHNICAL.md             技術文檔：架構、閾值、構建與發布流程
└── chuandazhilan-skill/
    ├── SKILL.md                  主檔：路由、底線、主幹、門禁
    ├── agents/                   顯示名與面板配置
    ├── references/               6 份細則
    ├── scripts/verify_ledger.py  台帳裁決器
    └── assets/                   台帳範本
```

## 驗證

```bash
python install.py --verify-only
python chuandazhilan-skill/scripts/verify_ledger.py chuandazhilan-skill/assets/evidence-ledger.template.json
```

第二條應輸出「待驗證」與門禁原因，代表公式與門禁邏輯正常。

## 版本與授權

- 版本 3.0.1（3.0.0 為首次封裝；3.0.1 補 LICENSE 與技術文檔，無行為變更）。後續升級依 `references/evolution-protocol.md` 的 E0—E7 流程，版本號寫入台帳 `skill_version`。
- 本倉庫為原始碼版，不含 `MANIFEST.sha256`，安裝器會提示「原始碼模式」並跳過雜湊校驗；需要逐檔校驗的發行包另行提供。
- 授權：MIT，見 [LICENSE](LICENSE)。轉載請保留本倉庫連結。
