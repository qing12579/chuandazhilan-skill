# 跨 Agent 通用接入約定

本檔解決一個問題：同一個技能要被不同 Agent（有視覺／無視覺、有工具／無工具、有記憶／無記憶、多 Agent 分工）用出同一套結論。做法是把「判斷」和「裁決」分開——判斷靠 LLM 讀材料，裁決靠固定公式與台帳。

## 一、能力探測（開跑前 10 秒確認，寫進輸出第一行）

| 能力 | 探測方式 | 缺失時標記 |
|---|---|---|
| 圖片理解 | 能否描述圖中細節（織紋、褶皺、背景） | `vision: false` |
| 影片理解 | 能否抽取關鍵幀與判斷連續性 | `video: false` |
| 反向搜圖／聯網 | 有無搜尋工具 | `web: false` |
| 腳本執行 | 能否執行 python3 | `script: false` |
| 檔案／記憶持久化 | 能否保存台帳 | `persist: false` |

## 二、降級路徑（缺能力不得跳過審計）

| 缺失 | 允許做 | 禁止做 |
|---|---|---|
| 無圖片理解 | 依文案、時間、帳號、比例做 A 類與部分 B 類審計 | 判斷色差、面料、版型、AI 生成（C 類只能標「未檢測」） |
| 無影片理解 | 記錄時長、發布時間、是否同帳號 | 給影片真實性分 |
| 無聯網 | 店內重複圖檢測 | 聲稱查過全網重複；只能寫「全網重複未檢測」 |
| 無腳本執行 | 手算有效權重並寫出乘積算式 | 輸出沒有算式的分數 |
| 無持久化 | 在回覆末尾附完整台帳 JSON | 假裝記得上一輪 |

降級後必須在輸出的「淨化日誌」寫明：`本次能力受限：vision=false，C 類未檢測`。

## 三、輸入契約

最小可用輸入：

1. 商品：品名、品類、價格、尺碼表（或明確「無尺碼表」）。
2. 使用者：身高體重、身形描述、膚色冷暖、本次意圖（至少一項）。
3. 材料：至少一條評價類材料；沒有就寫「無評價材料」。

缺哪一項，就在輸出第 11 節寫補充請求，不得自行補全。使用者只給一張商品圖時，仍可跑 L0—L2，結論上限「待驗證」。

## 四、輸出契約（最小五段）

1. 證據台帳摘要（含能力標記與版本號）。
2. 評價真實性審計結論（含疑似刷單占比、獨立來源數）。
3. 匹配與色彩結論（或「無法判斷」+ 缺什麼）。
4. 評分與決策（含觸發門禁編號）。
5. 缺失證據與補充請求。

完整 11 節版見 `scoring-decision-templates.md`。長度可壓，順序不可亂，缺段即不合規。

## 五、證據台帳 schema

```json
{
  "skill_version": "3.0.0",
  "mode": "analyze",
  "rollback_point": "3.0.0",
  "capabilities": {"vision": true, "video": false, "web": true, "script": true, "persist": true},
  "product": {"name": "", "category": "上衣", "price": 0, "size_chart": true},
  "person": {"height_cm": 0, "weight_kg": 0, "shape": "", "skin_tone": "", "intents": []},
  "evidence": [
    {
      "id": "E01",
      "type": "buyer_photo",
      "source": "comment",
      "base_weight": 0.9,
      "authenticity": 0.8,
      "independence": 1.0,
      "audited": true,
      "flags": [],
      "treatment": "adopt",
      "exclude": false,
      "note": "自然光三角度，含身高體重與缺點描述"
    }
  ],
  "scores": {
    "store_truth": 12,
    "review_truth": 11,
    "ai_match_truth": 15,
    "person_match": 15,
    "image_consistency": 12,
    "color": 7,
    "scene_wardrobe": 8
  },
  "decision": "verify",
  "gate": ["獨立來源<2"],
  "missing": ["缺少自然光背面圖"]
}
```

`type` 建議值：`buyer_photo`、`review_text`、`negative_review`、`video`、`followup_review`、`tag`、`size_chart`、`studio_photo`、`ai_copy`、`user_selfie`。

`treatment` 建議值：`adopt`、`adopt_high`、`downweight`、`flag`、`exclude`。

## 六、台帳裁決（可由腳本或手算）

`scripts/verify_ledger.py` 做四件事，任何 Agent 呼叫都得到同一結果：

1. 逐條計算有效權重並套上限。
2. 算疑似刷單占比與獨立來源數。
3. 加總評分並檢查七項門禁。
4. 輸出 `decision` 與 `gate` 清單。

無腳本時按 `evidence-and-weights.md` 的公式手算，並把算式寫進輸出。

## 七、多 Agent 分工交接欄位

單 Agent 自行完成全部；拆分時按下列邊界交接，交接物固定為台帳 JSON 片段。

| 角色 | 只做 | 交出 |
|---|---|---|
| Collector | 收商品資訊、尺碼表、評論、曬圖、視頻、使用者自拍 | `product`、`person`、`evidence[]`（全部 `audited:false`） |
| Auditor | 跑 L1、L2、L2.5 | 補齊每條的 `authenticity`、`independence`、`flags`、`treatment` |
| Matcher | 跑 L3—L6 | 匹配矩陣、色彩結論、`scores.person_match` 等 |
| DecisionMaker | L7 裁決 | `scores`、`decision`、`gate`、`missing` |
| Evolver | E0—E7 | 候選補丁、回歸報告、新 `skill_version`、`rollback_point` |

交接紅線：Auditor 不得改 `product`；Matcher 不得改 `authenticity`；DecisionMaker 不得自行加分；Evolver 不得改 14 條底線。

## 八、措辭與合規

- 對外只寫「疑似刷單／疑似盜圖／疑似 AI 生成／待驗證」。
- 不點名指控商家，不引用商家隱私資訊。
- 生成圖一律標「非實物保證」。
- 不因使用者催促而跳過審計；跳過即視為本次輸出無效，需重跑。
