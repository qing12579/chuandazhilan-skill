#!/usr/bin/env python3
"""真實性穿搭指南 Skill —— 離線安裝器（Python 3.8+，零第三方依賴）。

用法:
    python install.py                      # 安裝到預設目錄
    python install.py --target "D:\\Tools\\chuandazhilan-skill"
    python install.py --skills-dir "<某個 Agent 的 .user_skills 目錄>"
    python install.py --verify-only        # 只校驗完整性，不寫入
    python install.py --force              # 目標已存在時覆蓋（預設改為備份後寫入）

預設目錄: Windows 為 D:\\Tools\\chuandazhilan-skill，
其他系統為 ~/Tools/chuandazhilan-skill。
"""

import argparse
import hashlib
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

SKILL_DIR_NAME = "chuandazhilan-skill"
MANIFEST_NAME = "MANIFEST.sha256"
PACKAGE_ROOT = Path(__file__).resolve().parent
SKILL_SOURCE = PACKAGE_ROOT / SKILL_DIR_NAME


def default_target():
    if os.name == "nt":
        return Path("D:/Tools") / SKILL_DIR_NAME
    return Path.home() / "Tools" / SKILL_DIR_NAME


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest():
    manifest_path = PACKAGE_ROOT / MANIFEST_NAME
    if not manifest_path.exists():
        return None
    entries = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        entries[parts[1].strip()] = parts[0].strip()
    return entries


def verify():
    if not SKILL_SOURCE.is_dir():
        return False, [f"找不到技能目錄: {SKILL_SOURCE}"]

    manifest = read_manifest()
    if manifest is None:
        print(f"  未提供 {MANIFEST_NAME}，跳過雜湊校驗（原始碼模式）")
        return True, []

    problems = []
    for rel, expected in manifest.items():
        path = PACKAGE_ROOT / rel
        if not path.is_file():
            problems.append(f"缺少檔案: {rel}")
            continue
        actual = sha256_of(path)
        if actual != expected:
            problems.append(f"校驗不符: {rel}")

    present = {
        str(p.relative_to(PACKAGE_ROOT)).replace("\\", "/")
        for p in SKILL_SOURCE.rglob("*")
        if p.is_file()
    }
    for extra in sorted(present - set(manifest)):
        problems.append(f"未列入清單的檔案: {extra}")

    return (not problems), problems


def backup_existing(dest):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = dest.with_name(f"{dest.name}.bak-{stamp}")
    shutil.move(str(dest), str(backup))
    return backup


def install_to(dest, force=False):
    dest = Path(dest).expanduser()
    dest.parent.mkdir(parents=True, exist_ok=True)

    if dest.exists():
        if force:
            shutil.rmtree(str(dest))
        else:
            backup = backup_existing(dest)
            print(f"  已存在，舊版備份為: {backup}")

    shutil.copytree(str(SKILL_SOURCE), str(dest))
    return dest


def count_files(root):
    return sum(1 for p in Path(root).rglob("*") if p.is_file())


def main(argv=None):
    parser = argparse.ArgumentParser(description="安裝真實性穿搭指南 Skill")
    parser.add_argument("--target", help="技能安裝目錄（預設見 --help 說明）")
    parser.add_argument("--skills-dir", help="額外複製到某個 Agent 的 user skills 目錄")
    parser.add_argument("--verify-only", action="store_true", help="只校驗，不寫入")
    parser.add_argument("--force", action="store_true", help="目標存在時直接覆蓋，不備份")
    args = parser.parse_args(argv)

    print("真實性穿搭指南 Skill 3.0.1")
    print(f"來源: {SKILL_SOURCE}")

    ok, problems = verify()
    if not ok:
        print("完整性校驗失敗:")
        for item in problems:
            print(f"  - {item}")
        return 2
    print(f"完整性校驗通過（{count_files(SKILL_SOURCE)} 個檔案）")

    if args.verify_only:
        return 0

    target = Path(args.target).expanduser() if args.target else default_target()
    installed = install_to(target, force=args.force)
    print(f"已安裝到: {installed}")

    if args.skills_dir:
        skills_dir = Path(args.skills_dir).expanduser()
        dest = skills_dir / SKILL_DIR_NAME
        dest_parent_ok = skills_dir.exists()
        if not dest_parent_ok:
            print(f"  提醒: 技能根目錄不存在，已建立 -> {skills_dir}")
        registered = install_to(dest, force=args.force)
        print(f"已註冊到 Agent 技能目錄: {registered}")

    print("")
    print("下一步:")
    print("  1) 確認 SKILL.md 存在，且同目錄下有 agents/、references/、scripts/、assets/")
    print("  2) 若 Agent 需要重啟或重掃技能，重啟後即可用「這件能買嗎」「評價是不是刷的」觸發")
    print("  3) 台帳裁決自檢: python scripts/verify_ledger.py assets/evidence-ledger.template.json")
    if os.name != "nt":
        print("  4) 權限不足時加 sudo，或改用 --target 指到有寫入權限的目錄")
    return 0


if __name__ == "__main__":
    sys.exit(main())
