#!/usr/bin/env python3
"""證據台帳裁決器 —— 讓不同 Agent 對同一份證據得出同一個決策。

用法:
    python3 verify_ledger.py ledger.json
    python3 verify_ledger.py ledger.json --json

只依賴 Python 標準庫。輸入格式見 assets/evidence-ledger.template.json，
規則見 references/evidence-and-weights.md 與 references/scoring-decision-templates.md。
"""

import argparse
import json
import sys

REVIEW_TYPES = {
    "buyer_photo",
    "review_text",
    "negative_review",
    "video",
    "followup_review",
}

DEFAULT_AUTH_UNAUDITED = 0.3
CAP_UNAUDITED = 0.5
CAP_SHILL = 0.1
CAP_STOLEN = 0.1
CAP_AI = 0.1
CAP_MODEL_AI_COPY = 0.2

SCORE_MAX = {
    "store_truth": 15.0,
    "review_truth": 15.0,
    "ai_match_truth": 15.0,
    "person_match": 20.0,
    "image_consistency": 15.0,
    "color": 10.0,
    "scene_wardrobe": 10.0,
}

TRUTH_KEYS = ("store_truth", "review_truth", "ai_match_truth")
SHILL_RATIO_LIMIT = 0.40
MIN_INDEPENDENT_SOURCES = 2
AUTH_TRUSTED = 0.60
INDEPENDENCE_TRUSTED = 0.80
RECOMMEND_SCORE = 80.0
VERIFY_SCORE = 60.0

RANK = {"abandon": 0, "verify": 1, "recommend": 2}


def as_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def cap_decision(decision, ceiling):
    return decision if RANK[decision] <= RANK[ceiling] else ceiling


def evaluate(ledger):
    warnings = []
    evidence = ledger.get("evidence") or []
    if not isinstance(evidence, list):
        raise SystemExit("evidence 必須是陣列")

    rows = []
    review_total = 0
    shill_hits = 0
    sources = set()
    adopted_unverified = 0
    adopted_verified = 0

    for raw in evidence:
        item = dict(raw)
        eid = str(item.get("id") or f"E{len(rows) + 1:02d}")
        etype = str(item.get("type") or "unknown")
        flags = item.get("flags") or []
        if not isinstance(flags, list):
            flags = [flags]
        flags = [str(f) for f in flags]
        audited = bool(item.get("audited"))
        is_review = etype in REVIEW_TYPES

        base = clamp(as_float(item.get("base_weight")), 0.0, 1.0)
        auth = clamp(as_float(item.get("authenticity"), DEFAULT_AUTH_UNAUDITED))
        indep = clamp(as_float(item.get("independence"), 0.5))

        cap = 1.0
        if is_review and not audited:
            auth = min(auth, DEFAULT_AUTH_UNAUDITED)
            cap = min(cap, CAP_UNAUDITED)
            if "unaudited" not in flags:
                flags.append("unaudited")
        if "shill" in flags or "template" in flags:
            auth = min(auth, 0.2)
            cap = min(cap, CAP_SHILL)
        if "stolen" in flags:
            auth = min(auth, 0.1)
            cap = min(cap, CAP_STOLEN)
        if "ai" in flags:
            auth = min(auth, 0.2)
            cap = min(cap, CAP_AI)
        if etype == "ai_copy":
            cap = min(cap, CAP_MODEL_AI_COPY)
        if "overedit" in flags:
            cap = min(cap, 0.5)

        effective_raw = min(clamp(base * auth * indep), cap)

        exclude = bool(item.get("exclude")) or "shill" in flags or "stolen" in flags
        effective = 0.0 if exclude else effective_raw

        if is_review:
            review_total += 1
            if "shill" in flags or "template" in flags:
                shill_hits += 1

        source_key = str(item.get("source_key") or item.get("source") or eid)
        if not exclude and audited and auth >= AUTH_TRUSTED and indep >= INDEPENDENCE_TRUSTED:
            sources.add(source_key)

        if not exclude and effective > 0:
            if audited and auth >= AUTH_TRUSTED:
                adopted_verified += 1
            else:
                adopted_unverified += 1

        rows.append(
            {
                "id": eid,
                "type": etype,
                "source": str(item.get("source") or ""),
                "base_weight": round(base, 4),
                "authenticity": round(auth, 4),
                "independence": round(indep, 4),
                "cap": round(cap, 4),
                "effective": round(effective, 4),
                "effective_raw": round(effective_raw, 4),
                "flags": sorted(set(flags)),
                "excluded": exclude,
                "treatment": str(item.get("treatment") or ("exclude" if exclude else "adopt")),
            }
        )

    shill_ratio = (shill_hits / review_total) if review_total else 0.0
    independent_sources = len(sources)

    scores = ledger.get("scores") or {}
    normalized = {}
    for key, maximum in SCORE_MAX.items():
        if key not in scores:
            warnings.append(f"scores 缺少 {key}，按 0 計")
        normalized[key] = round(clamp(as_float(scores.get(key)), 0.0, maximum), 2)
    total = round(sum(normalized.values()), 2)
    total_max = sum(SCORE_MAX.values())

    gates = []
    ceiling = "recommend"

    for key in TRUTH_KEYS:
        if normalized[key] / SCORE_MAX[key] < 0.60:
            gates.append(f"{key} 低於 60%（{normalized[key]}/{SCORE_MAX[key]}）")
            ceiling = cap_decision(ceiling, "verify")

    if shill_ratio >= SHILL_RATIO_LIMIT:
        gates.append(f"疑似刷單占比 {shill_ratio:.0%} ≥40%")
        ceiling = cap_decision(ceiling, "verify")

    if review_total == 0:
        gates.append("評價類證據為 0，評價真實性不可評")
        ceiling = cap_decision(ceiling, "verify")
    elif independent_sources < MIN_INDEPENDENT_SOURCES:
        gates.append(f"獨立來源 {independent_sources} <2")
        ceiling = cap_decision(ceiling, "verify")

    if adopted_unverified > 0 and adopted_verified == 0:
        gates.append("可用真實證據僅來自未審計材料")
        ceiling = cap_decision(ceiling, "verify")

    if total >= RECOMMEND_SCORE:
        decision = "recommend"
    elif total >= VERIFY_SCORE:
        decision = "verify"
    else:
        decision = "abandon"

    if gates and decision == "recommend":
        decision = "verify"
    decision = cap_decision(decision, ceiling)
    if gates and total < VERIFY_SCORE:
        decision = "abandon"

    unverified_claims = [
        row["id"] for row in rows if row["type"] == "ai_copy" and not row["excluded"]
    ]

    return {
        "skill_version": ledger.get("skill_version", "unknown"),
        "mode": ledger.get("mode", "analyze"),
        "rows": rows,
        "review_total": review_total,
        "shill_hits": shill_hits,
        "shill_ratio": round(shill_ratio, 4),
        "independent_sources": independent_sources,
        "scores": normalized,
        "total": total,
        "total_max": total_max,
        "gates": gates,
        "decision": decision,
        "low_weight_only": unverified_claims,
        "warnings": warnings,
    }


def render(result):
    lines = []
    lines.append(f"版本 {result['skill_version']} / 模式 {result['mode']}")
    lines.append("")
    lines.append("證據明細（有效權重 = 基礎權重 × 真實性分 × 獨立性係數，再套上限）")
    for row in result["rows"]:
        shown = row["effective_raw"] if row["excluded"] else row["effective"]
        lines.append(
            "  {id} {type:<16} {b:.2f} × {a:.2f} × {i:.2f} = {e:.3f}"
            "{cap}{flag}{drop}".format(
                id=row["id"],
                type=row["type"],
                b=row["base_weight"],
                a=row["authenticity"],
                i=row["independence"],
                e=shown,
                cap=f"（上限 {row['cap']:.2f}）" if row["cap"] < 1.0 else "",
                flag=f" [{','.join(row['flags'])}]" if row["flags"] else "",
                drop=" → 剔除" if row["excluded"] else "",
            )
        )
    lines.append("")
    lines.append(
        f"評價類證據 {result['review_total']} 條，疑似刷單 {result['shill_hits']} 條，"
        f"占比 {result['shill_ratio']:.0%}；獨立來源 {result['independent_sources']} 個"
    )
    lines.append("")
    lines.append("評分")
    for key, value in result["scores"].items():
        lines.append(f"  {key:<20} {value:>5} / {SCORE_MAX[key]:.0f}")
    lines.append(f"  合計 {result['total']} / {result['total_max']:.0f}")
    lines.append("")
    if result["gates"]:
        lines.append("觸發門禁")
        for gate in result["gates"]:
            lines.append(f"  - {gate}")
    else:
        lines.append("觸發門禁：無")
    if result["warnings"]:
        lines.append("")
        lines.append("警告")
        for item in result["warnings"]:
            lines.append(f"  - {item}")
    lines.append("")
    meaning = {
        "recommend": "推薦",
        "verify": "待驗證",
        "abandon": "放棄",
    }
    lines.append(f"決策：{result['decision']}（{meaning[result['decision']]}）")
    return "\n".join(lines)


def main(argv):
    parser = argparse.ArgumentParser(description="證據台帳裁決器")
    parser.add_argument("ledger", help="台帳 JSON 路徑")
    parser.add_argument("--json", action="store_true", help="以 JSON 輸出")
    args = parser.parse_args(argv)

    with open(args.ledger, "r", encoding="utf-8") as handle:
        ledger = json.load(handle)

    result = evaluate(ledger)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
