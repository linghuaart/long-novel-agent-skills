#!/usr/bin/env python3
"""Reusable local engineering toolkit for multi-volume long-form novel projects.

Zero external dependencies (Python 3 stdlib only).

Subcommands:
  init                  Scaffold standard 01..06 directories and blank ledger files.
  stats                 Count pure Han characters & chapters across volumes/book.
  check-continuity      Validate typo_watch drift, meta-code leaks & overdue hooks.
  prose-audit           Run natural-chinese-prose/scripts/audit_prose_patterns.py.
  pack-volume           Export a single volume to clean TXT and standard DOCX.
  pack-book             Export all final chapters to full-book TXT and DOCX.
  export-pitch-sample   Build a 3-chapter blind-test or 30k-word pitch sample.
  export-clean-chapters Export clean plain-text upload files (e.g. Day 1 Ch001-Ch006).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

META_LEAK_PATTERNS = [
    (re.compile(r"\bF\d{2}\b"), "伏笔编号元信息(FXX)"),
    (re.compile(r"\bVol\d{2}\b", re.IGNORECASE), "分卷代号元信息(VolXX)"),
    (re.compile(r"\bch\d{3}\b", re.IGNORECASE), "章节文件名元信息(chXXX)"),
    (re.compile(r"【(?:注|编辑注|AI注|伏笔|回收)[:：]"), "括号内创作备注"),
]


def resolve_project_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env = os.environ.get("NOVEL_PROJECT_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    cwd = Path.cwd().resolve()
    for candidate in [cwd, *cwd.parents]:
        if (candidate / "03_正文手稿").exists() or (candidate / "02_故事圣经").exists():
            return candidate
    return cwd


def find_audit_script(project_root: Path) -> Path | None:
    rel = Path(".agents/skills/natural-chinese-prose/scripts/audit_prose_patterns.py")
    for base in [project_root, *project_root.parents]:
        cand = base / rel
        if cand.exists():
            return cand
    return None


def count_han(text: str) -> int:
    return sum(0x4E00 <= ord(c) <= 0x9FFF for c in text)


def count_non_ws(text: str) -> int:
    return sum(1 for c in text if not c.isspace())


def collect_final_chapters(manuscript_dir: Path, volume_filter: str | None = None) -> list[Path]:
    if not manuscript_dir.exists():
        return []
    vols = sorted(p for p in manuscript_dir.iterdir() if p.is_dir() and p.name.startswith("Vol"))
    if volume_filter:
        vols = [v for v in vols if v.name.lower() == volume_filter.lower()]
    chapters: list[Path] = []
    for v in vols:
        finals = sorted(v.glob("ch*_final.md")) or sorted(v.glob("ch*_final.txt"))
        chapters.extend(finals)
    return chapters


def extract_chapter_num(path: Path) -> int:
    m = re.search(r"ch(\d+)", path.name, re.IGNORECASE)
    return int(m.group(1)) if m else 0


def cmd_init(args: argparse.Namespace, root: Path) -> int:
    dirs = [
        "01_市场扫榜与立项",
        "02_故事圣经",
        "03_正文手稿/Vol01",
        "04_质量门禁与工具",
        "05_版权衍生资产包/试读样章包",
        "05_版权衍生资产包/成稿导出",
        "06_连载与流量经营",
    ]
    for d in dirs:
        (root / d).mkdir(parents=True, exist_ok=True)

    ledger_path = root / "02_故事圣经/04_时间线与资产账本.json"
    if not ledger_path.exists():
        ledger_stub = {
            "book_title": args.title,
            "version": "1.0",
            "target_han": args.target_han,
            "core_numbers": {},
            "typo_watch": {},
            "chapters": [],
        }
        ledger_path.write_text(json.dumps(ledger_stub, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    foreshadow_path = root / "02_故事圣经/05_伏笔埋设与回收账本.md"
    if not foreshadow_path.exists():
        foreshadow_path.write_text(
            f"# 05 伏笔埋设与回收账本：《{args.title}》\n\n"
            "> 状态约定：`待埋设` → `已埋设(chXXX)` → `推进中(chXXX)` → `已回收(chXXX)`。\n\n"
            "| 伏笔编号 | 埋设章节 | 表面误导 | 真实含义 | 计划回收章节 | 当前状态 |\n"
            "| :--- | :--- | :--- | :--- | :--- | :--- |\n",
            encoding="utf-8",
        )

    readme_path = root / "README.md"
    if not readme_path.exists():
        readme_path.write_text(
            f"# 中长篇小说项目：《{args.title}》（主控看板）\n\n"
            f"- 目标字数：{args.target_han:,} 纯汉字\n"
            "- 当前阶段：Gate-0 立项准备中\n",
            encoding="utf-8",
        )

    print(f"已初始化长篇项目骨架：{root}")
    return 0


def cmd_stats(args: argparse.Namespace, root: Path) -> int:
    manuscript_dir = root / "03_正文手稿"
    vols = sorted(p for p in manuscript_dir.iterdir() if p.is_dir() and p.name.startswith("Vol")) if manuscript_dir.exists() else []
    target_han = args.target_han
    ledger_json = root / "02_故事圣经/04_时间线与资产账本.json"
    if target_han <= 0 and ledger_json.exists():
        try:
            target_han = int(json.loads(ledger_json.read_text(encoding="utf-8")).get("target_han", 500_000))
        except Exception:
            target_han = 500_000
    if target_han <= 0:
        target_han = 500_000

    total_han = 0
    total_chapters = 0
    per_vol = []
    for v in vols:
        finals = sorted(v.glob("ch*_final.md")) or sorted(v.glob("ch*_final.txt"))
        drafts = sorted(v.glob("ch*_draft.md")) or sorted(v.glob("ch*_draft.txt"))
        vol_han = sum(count_han(p.read_text(encoding="utf-8")) for p in finals)
        total_han += vol_han
        total_chapters += len(finals)
        per_vol.append({
            "volume": v.name,
            "final_chapters": len(finals),
            "draft_chapters": len(drafts),
            "final_han": vol_han,
            "avg_han_per_chapter": round(vol_han / len(finals)) if finals else 0,
        })

    report = {
        "project_root": str(root),
        "target_han": target_han,
        "total_final_chapters": total_chapters,
        "total_final_han": total_han,
        "completion_pct": round(total_han / target_han * 100, 2),
        "volumes": per_vol,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"长篇进度：{total_han:,} / {target_han:,} 汉字（{report['completion_pct']}%）｜ 已定稿 {total_chapters} 章")
        for row in per_vol:
            print(f"  - {row['volume']}: 定稿 {row['final_chapters']} 章（初稿 {row['draft_chapters']} 章）｜ {row['final_han']:,} 字 ｜ 均章 {row['avg_han_per_chapter']} 字")
    return 0


def cmd_check_continuity(args: argparse.Namespace, root: Path) -> int:
    manuscript_dir = root / "03_正文手稿"
    bible_dir = root / "02_故事圣经"
    chapters = collect_final_chapters(manuscript_dir)
    latest_ch = max((extract_chapter_num(c) for c in chapters), default=0)
    warnings: list[str] = []
    info: dict[str, object] = {
        "project_root": str(root),
        "latest_final_chapter": latest_ch,
        "checked_chapters": len(chapters),
    }

    ledger_json = bible_dir / "04_时间线与资产账本.json"
    typo_map: dict[str, str] = {}
    if ledger_json.exists():
        try:
            data = json.loads(ledger_json.read_text(encoding="utf-8"))
            info["ledger_entries"] = len(data) if isinstance(data, list) else len(data.get("chapters", []))
            if isinstance(data, dict):
                typo_map = data.get("typo_watch", {}) or {}
        except Exception as exc:
            warnings.append(f"04_时间线与资产账本.json 解析失败：{exc}")
    else:
        info["ledger_entries"] = 0

    for ch_path in chapters:
        body = ch_path.read_text(encoding="utf-8")
        for wrong, right in typo_map.items():
            cnt = body.count(wrong)
            if cnt:
                warnings.append(f"[{ch_path.name}] 检测到疑似拼写漂移「{wrong}」({cnt}次)，应为「{right}」")
        if not args.skip_meta_check:
            for pat, label in META_LEAK_PATTERNS:
                m = pat.search(body)
                if m:
                    warnings.append(f"[{ch_path.name}] 检测到疑似{label}泄漏：{m.group(0)}")

    foreshadow_md = bible_dir / "05_伏笔埋设与回收账本.md"
    if foreshadow_md.exists():
        for line in foreshadow_md.read_text(encoding="utf-8").splitlines():
            if not line.strip().startswith("|") or "---" in line or "伏笔编号" in line:
                continue
            cols = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cols) >= 6:
                fid, _planted, _surface, _truth, target_ch, status = cols[:6]
                m = re.search(r"(\d+)", target_ch)
                if m and "已回收" not in status:
                    due = int(m.group(1))
                    if latest_ch > due + args.grace_chapters:
                        warnings.append(f"伏笔 {fid}（计划第{due}章回收，当前已写至第{latest_ch}章，状态：{status}）")

    result = {"status": "warn" if warnings else "ok", **info, "warnings": warnings}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"连续性体检状态：{result['status']}（已定稿至第 {latest_ch} 章，共 {len(chapters)} 章）")
        if warnings:
            for w in warnings:
                print(f"  ! {w}")
        else:
            print("  ✓ 未发现拼写漂移、元信息泄漏或超期未回收伏笔。")
    return 0


def cmd_prose_audit(args: argparse.Namespace, root: Path) -> int:
    audit_script = find_audit_script(root)
    if not audit_script:
        print("ERROR: 未找到 .agents/skills/natural-chinese-prose/scripts/audit_prose_patterns.py", file=sys.stderr)
        return 1
    cmd = [sys.executable, str(audit_script), *args.paths]
    if args.json:
        cmd.append("--json")
    return subprocess.call(cmd)


def write_standard_docx(title: str, paragraphs: list[tuple[str, bool]], out_path: Path) -> None:
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        "</Relationships>"
    )

    def make_p(text: str, is_heading: bool = False, size: int = 24) -> str:
        bold = "<w:b/>" if is_heading else ""
        sz = 32 if is_heading and size == 32 else (28 if is_heading else size)
        return (
            '<w:p><w:pPr><w:spacing w:line="360" w:lineRule="auto" w:before="0" w:after="120"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="宋体" w:eastAsia="宋体" w:hAnsi="宋体" w:cs="宋体"/>'
            f'{bold}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    body_xml = [make_p(title, is_heading=True, size=32)]
    for text, is_h in paragraphs:
        body_xml.append(make_p(text, is_heading=is_h))

    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
        + "".join(body_xml)
        + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr>'
        "</w:body></w:document>"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("word/document.xml", doc_xml)


def clean_markdown_chapter(raw: str) -> tuple[str, str]:
    """Strip Markdown heading/bold syntax into clean platform-upload plain text."""
    lines = [ln.rstrip() for ln in raw.strip().splitlines()]
    title_line = ""
    body_lines: list[str] = []
    for idx, ln in enumerate(lines):
        s = ln.strip()
        if idx == 0 and s.startswith("#"):
            title_line = s.lstrip("#").strip()
            continue
        if not s:
            continue
        s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
        s = re.sub(r"`([^`]+)`", r"\1", s)
        body_lines.append(s)
    if not title_line and body_lines:
        title_line = body_lines.pop(0)
    clean_text = title_line + "\n\n" + "\n\n".join(body_lines) + "\n"
    return title_line, clean_text


def chapters_to_blocks(chapters: list[Path]) -> tuple[str, list[tuple[str, bool]]]:
    txt_parts: list[str] = []
    docx_paras: list[tuple[str, bool]] = []
    for p in chapters:
        raw = p.read_text(encoding="utf-8").strip()
        txt_parts.append(raw)
        for line in raw.splitlines():
            s = line.strip()
            if not s:
                continue
            if s.startswith("#"):
                docx_paras.append((s.lstrip("#").strip(), True))
            else:
                docx_paras.append((s, False))
    return "\n\n".join(txt_parts) + "\n", docx_paras


def cmd_pack(args: argparse.Namespace, root: Path) -> int:
    chapters = collect_final_chapters(root / "03_正文手稿", args.volume)
    if not chapters:
        print("尚无符合条件的定稿章节（chXXX_final.md），跳过打包。")
        return 0
    out_dir = Path(args.out_dir) if args.out_dir else (root / "05_版权衍生资产包/成稿导出")
    out_dir.mkdir(parents=True, exist_ok=True)
    label = args.volume if args.volume else "全本合集"
    title = f"{args.title}_{label}" if args.title else label
    txt_content, docx_paras = chapters_to_blocks(chapters)
    txt_path = out_dir / f"{title}.txt"
    docx_path = out_dir / f"{title}.docx"
    txt_path.write_text(txt_content, encoding="utf-8")
    write_standard_docx(title, docx_paras, docx_path)
    print(f"已导出 {len(chapters)} 章（{count_han(txt_content):,} 汉字）：\n  - {txt_path}\n  - {docx_path}")
    return 0


def cmd_export_pitch_sample(args: argparse.Namespace, root: Path) -> int:
    chapters = collect_final_chapters(root / "03_正文手稿")
    if not chapters:
        print("尚无定稿章节，无法导出试读包。")
        return 0
    selected: list[Path] = []
    total = 0
    for ch in chapters:
        if args.max_chapters and len(selected) >= args.max_chapters:
            break
        han = count_han(ch.read_text(encoding="utf-8"))
        if args.max_han and total > 0 and total + han > args.max_han:
            break
        selected.append(ch)
        total += han
    out_dir = root / "05_版权衍生资产包/试读样章包"
    out_dir.mkdir(parents=True, exist_ok=True)
    name = args.name or f"试读样章_{len(selected)}章_{total}字"
    txt_content, docx_paras = chapters_to_blocks(selected)
    (out_dir / f"{name}.txt").write_text(txt_content, encoding="utf-8")
    write_standard_docx(name, docx_paras, out_dir / f"{name}.docx")
    print(f"试读包已生成（{len(selected)} 章，{total:,} 汉字）：\n  - {out_dir / (name + '.txt')}\n  - {out_dir / (name + '.docx')}")
    return 0


def cmd_export_clean_chapters(args: argparse.Namespace, root: Path) -> int:
    chapters = collect_final_chapters(root / "03_正文手稿")
    selected = [c for c in chapters if args.start <= extract_chapter_num(c) <= args.end]
    if not selected:
        print(f"未找到第 {args.start}–{args.end} 章定稿。")
        return 1
    out_dir = Path(args.out_dir).expanduser().resolve() if args.out_dir else (root / f"06_连载与流量经营/04_首发上架物料包/Ch{args.start:03d}-Ch{args.end:03d}_纯净上传稿")
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = []
    total_han = 0
    total_non_ws = 0
    for ch in selected:
        num = extract_chapter_num(ch)
        title_line, clean_text = clean_markdown_chapter(ch.read_text(encoding="utf-8"))
        safe_title = re.sub(r"[^\w\u4e00-\u9fff]+", "_", title_line).strip("_")
        out_file = out_dir / f"ch{num:03d}_{safe_title}.txt"
        out_file.write_text(clean_text, encoding="utf-8")
        body_only = "\n".join(clean_text.splitlines()[1:])
        han = count_han(body_only)
        nws = count_non_ws(body_only)
        total_han += han
        total_non_ws += nws
        summary.append({"chapter": num, "title": title_line, "file": str(out_file), "body_han": han, "body_non_ws": nws})
    if args.json:
        print(json.dumps({"out_dir": str(out_dir), "count": len(summary), "total_body_han": total_han, "total_body_non_ws": total_non_ws, "chapters": summary}, ensure_ascii=False, indent=2))
    else:
        print(f"已导出 {len(summary)} 章纯净上传稿至 {out_dir}（正文合计 {total_han:,} 纯汉字 / {total_non_ws:,} 非空白字符）：")
        for s in summary:
            print(f"  - {Path(s['file']).name} ({s['body_han']:,} 汉字 / {s['body_non_ws']:,} 字符)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="商业中长篇小说通用本地工程与质检工具")
    ap.add_argument("--project-root", default=None, help="小说项目根目录（默认自动向上定位含 03_正文手稿 的目录）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="初始化标准 01–06 目录与空白账本骨架")
    p_init.add_argument("--title", required=True, help="作品暂定名")
    p_init.add_argument("--target-han", type=int, default=500_000, help="目标纯汉字数")
    p_init.set_defaults(func=cmd_init)

    p_stats = sub.add_parser("stats", help="统计分卷与全书定稿字数")
    p_stats.add_argument("--target-han", type=int, default=0)
    p_stats.add_argument("--json", action="store_true")
    p_stats.set_defaults(func=cmd_stats)

    p_cont = sub.add_parser("check-continuity", help="检查拼写漂移、元信息泄漏与超期未回收伏笔")
    p_cont.add_argument("--grace-chapters", type=int, default=5, help="伏笔允许延迟回收宽限章数")
    p_cont.add_argument("--skip-meta-check", action="store_true", help="跳过元信息泄漏扫描")
    p_cont.add_argument("--json", action="store_true")
    p_cont.set_defaults(func=cmd_check_continuity)

    p_audit = sub.add_parser("prose-audit", help="调用 natural-chinese-prose 节奏体检脚本")
    p_audit.add_argument("paths", nargs="+")
    p_audit.add_argument("--json", action="store_true")
    p_audit.set_defaults(func=cmd_prose_audit)

    p_vol = sub.add_parser("pack-volume", help="打包指定分卷为 TXT + DOCX")
    p_vol.add_argument("--volume", required=True, help="例如 Vol01")
    p_vol.add_argument("--title", default="")
    p_vol.add_argument("--out-dir", default="")
    p_vol.set_defaults(func=cmd_pack)

    p_book = sub.add_parser("pack-book", help="打包全本定稿为 TXT + DOCX")
    p_book.add_argument("--title", default="全书定稿")
    p_book.add_argument("--out-dir", default="")
    p_book.set_defaults(volume=None, func=cmd_pack)

    p_pitch = sub.add_parser("export-pitch-sample", help="导出前N章盲测包或前3万字版权试读包")
    p_pitch.add_argument("--max-chapters", type=int, default=3)
    p_pitch.add_argument("--max-han", type=int, default=0)
    p_pitch.add_argument("--name", default="")
    p_pitch.set_defaults(func=cmd_export_pitch_sample)

    p_clean = sub.add_parser("export-clean-chapters", help="导出无 Markdown 符号的纯净上传 TXT 章节（供上架平台使用）")
    p_clean.add_argument("--start", type=int, default=1)
    p_clean.add_argument("--end", type=int, default=6)
    p_clean.add_argument("--out-dir", default="")
    p_clean.add_argument("--json", action="store_true")
    p_clean.set_defaults(func=cmd_export_clean_chapters)
    return ap


def main() -> int:
    args = build_parser().parse_args()
    root = resolve_project_root(args.project_root)
    return args.func(args, root)


if __name__ == "__main__":
    raise SystemExit(main())
