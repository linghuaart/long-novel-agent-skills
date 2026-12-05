#!/usr/bin/env python3
"""Zero-PIL visual asset renderer for novel launches (macOS Headless Chrome + sips).

Renders:
  1. Commercial book covers (600x800 JPG for Tomato/Qimao/Douban + 900x1200 high-res).
  2. 1080x1440 (3:4 portrait) Xiaohongshu / Douyin suspense hook cover & content cards.

Usage:
  python3 render_launch_visuals.py --config launch_visuals.json
  python3 render_launch_visuals.py --print-sample-config
"""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]


def find_chrome() -> str:
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
    found = shutil.which("google-chrome") or shutil.which("chromium")
    if found:
        return found
    raise FileNotFoundError("未找到 Google Chrome / Chromium 可执行文件，无法执行无头渲染。")


def render_html_to_png(chrome_bin: str, html_str: str, width: int, height: int, out_png: Path) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html_str)
        html_path = Path(f.name)
    try:
        subprocess.run(
            [
                chrome_bin,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--window-size={width},{height}",
                "--force-device-scale-factor=1",
                f"--screenshot={out_png}",
                f"file://{html_path}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        html_path.unlink(missing_ok=True)


def convert_with_sips(src_png: Path, dst_jpg: Path, width: int, height: int, quality: int = 92) -> None:
    dst_jpg.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "sips",
            "-z",
            str(height),
            str(width),
            "-s",
            "format",
            "jpeg",
            "-s",
            "formatOptions",
            str(quality),
            str(src_png),
            "--out",
            str(dst_jpg),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def build_cover_html(spec: dict) -> str:
    bg = Path(spec["bg_image"]).expanduser().resolve()
    eyebrow = html.escape(spec.get("eyebrow", "法务审计 · 硬核悬疑商战"))
    badge = html.escape(spec.get("code_badge", ""))
    title = html.escape(spec["title"])
    subtitle = html.escape(spec.get("subtitle", ""))
    bottom_left_1 = html.escape(spec.get("bottom_left_line1", ""))
    bottom_left_2 = html.escape(spec.get("bottom_left_line2", ""))
    author = html.escape(spec["author"])
    badge_html = f'<div class="badge">{badge}</div>' if badge else ""
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8" /><style>
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{
  width:900px;height:1200px;overflow:hidden;position:relative;
  background:#090d14 url("file://{bg}") center/cover no-repeat;
  font-family:"PingFang SC","Songti SC","Hiragino Sans GB",sans-serif;color:#f4f0e6;
}}
.scrim{{
  position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(7,11,18,0.86) 0%,rgba(7,11,18,0.52) 34%,rgba(7,11,18,0.18) 58%,rgba(7,11,18,0.88) 100%);
}}
.frame{{
  position:absolute;inset:28px;border:1.5px solid rgba(226,199,146,0.34);
  display:flex;flex-direction:column;justify-content:space-between;padding:34px 40px 36px;
}}
.top-bar{{display:flex;justify-content:space-between;align-items:center;font-size:21px;letter-spacing:3px;color:#d9bc86;}}
.badge{{border:1px solid rgba(196,60,60,0.75);background:rgba(130,24,28,0.35);color:#f0b8b0;padding:6px 14px;font-family:"SF Mono",monospace;font-size:18px;letter-spacing:2px;}}
.hero{{text-align:center;margin-top:46px;margin-bottom:auto;}}
.title{{
  font-family:"Songti SC","STSong","PingFang SC",serif;font-size:138px;font-weight:900;letter-spacing:14px;padding-left:14px;
  background:linear-gradient(180deg,#fff7e6 0%,#e5c17d 68%,#c49348 100%);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;
  filter:drop-shadow(0 8px 24px rgba(0,0,0,0.78));
}}
.divider{{width:300px;height:2px;margin:26px auto 22px;background:linear-gradient(90deg,transparent,#c43c3c,transparent);}}
.subtitle{{font-size:29px;letter-spacing:3px;color:#eceef3;font-weight:600;text-shadow:0 3px 12px rgba(0,0,0,0.85);}}
.footer{{display:flex;justify-content:space-between;align-items:flex-end;gap:24px;}}
.hook1{{font-size:23px;color:#e5e8ee;margin-bottom:8px;letter-spacing:1px;}}
.hook2{{font-size:23px;color:#d94a4a;font-weight:700;letter-spacing:2px;}}
.author-box{{text-align:right;white-space:nowrap;}}
.author-label{{font-size:16px;letter-spacing:3px;color:#a59d8d;margin-bottom:4px;}}
.author{{font-size:34px;font-weight:700;color:#f5ebd4;letter-spacing:4px;}}
</style></head><body>
<div class="scrim"></div>
<div class="frame">
  <div class="top-bar"><span>{eyebrow}</span>{badge_html}</div>
  <div class="hero">
    <div class="title">{title}</div>
    <div class="divider"></div>
    <div class="subtitle">{subtitle}</div>
  </div>
  <div class="footer">
    <div><div class="hook1">{bottom_left_1}</div><div class="hook2">{bottom_left_2}</div></div>
    <div class="author-box"><div class="author-label">著 / AUTHOR</div><div class="author">{author}</div></div>
  </div>
</div>
</body></html>"""


def build_xhs_cover_html(card: dict) -> str:
    bg = Path(card["bg_image"]).expanduser().resolve()
    tag = html.escape(card.get("tag", "硬核悬疑 · 高能试读"))
    lines = [html.escape(x) for x in card["headline_lines"]]
    headline_html = "<br/>".join(lines)
    sub = html.escape(card.get("subline", ""))
    footer_left = html.escape(card.get("footer_left", ""))
    footer_right = html.escape(card.get("footer_right", "01 / 04"))
    font_size = int(card.get("headline_size_px", 64))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8" /><style>
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{
  width:1080px;height:1440px;overflow:hidden;position:relative;
  background:#0a0e16 url("file://{bg}") center/cover no-repeat;
  font-family:"PingFang SC","Hiragino Sans GB",sans-serif;color:#f5f7fa;
}}
.scrim{{
  position:absolute;inset:0;
  background:linear-gradient(180deg,rgba(8,12,20,0.86) 0%,rgba(8,12,20,0.45) 45%,rgba(8,12,20,0.88) 100%);
}}
.wrap{{position:absolute;inset:44px;border:1.5px solid rgba(255,255,255,0.16);padding:52px 50px 42px;display:flex;flex-direction:column;}}
.tag{{display:inline-block;align-self:flex-start;background:#b83333;color:#fff;font-size:26px;font-weight:700;letter-spacing:3px;padding:10px 22px;margin-bottom:44px;}}
h1{{font-size:{font_size}px;line-height:1.28;font-weight:900;color:#ffffff;text-shadow:0 6px 24px rgba(0,0,0,0.75);letter-spacing:1px;}}
.sub{{margin-top:auto;background:rgba(12,17,26,0.78);border-left:6px solid #e2c792;padding:28px 32px;font-size:32px;line-height:1.55;color:#eef2f7;font-weight:600;margin-bottom:36px;}}
.footer{{padding-top:24px;border-top:1px solid rgba(255,255,255,0.18);display:flex;justify-content:space-between;font-size:26px;color:#b8c1d1;}}
</style></head><body>
<div class="scrim"></div>
<div class="wrap">
  <div class="tag">{tag}</div>
  <h1>{headline_html}</h1>
  <div class="sub">{sub}</div>
  <div class="footer"><span>{footer_left}</span><span>{footer_right}</span></div>
</div>
</body></html>"""


def build_xhs_slide_html(card: dict) -> str:
    eyebrow = html.escape(card.get("eyebrow", "CASE 01"))
    title = html.escape(card["title"])
    bullets_html = "".join(f"<li>{item}</li>" for item in card.get("bullets_html", []))
    callout = card.get("callout_html", "")
    footer_left = html.escape(card.get("footer_left", ""))
    footer_right = html.escape(card.get("footer_right", ""))
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8" /><style>
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{
  width:1080px;height:1440px;overflow:hidden;
  background:linear-gradient(180deg,#10151d 0%,#0d121a 100%);
  color:#edf1f7;font-family:"PingFang SC","Hiragino Sans GB",sans-serif;
  display:flex;align-items:stretch;justify-content:center;padding:36px;
}}
.frame{{flex:1;border:1.5px solid rgba(255,255,255,0.10);padding:58px 54px 44px;display:flex;flex-direction:column;}}
.eyebrow{{font-family:"SF Mono","Menlo",monospace;font-size:27px;letter-spacing:3px;color:#e2c792;padding-bottom:14px;border-bottom:2.5px solid #b53a3a;display:inline-block;align-self:flex-start;margin-bottom:42px;}}
h1{{font-size:60px;line-height:1.26;font-weight:800;color:#f6f7fa;margin-bottom:52px;letter-spacing:1px;}}
ul{{list-style:none;display:flex;flex-direction:column;gap:38px;margin-bottom:60px;}}
li{{position:relative;padding-left:34px;font-size:35px;line-height:1.62;color:#d9e0ea;}}
li::before{{content:"";position:absolute;left:0;top:22px;width:11px;height:11px;border-radius:50%;background:#c43c3c;}}
.hl{{color:#e9c46a;font-weight:700;}}
.callout{{background:rgba(168,44,52,0.22);border-left:6px solid #c94040;padding:34px 36px;font-size:34px;line-height:1.68;font-weight:600;color:#f2f4f8;}}
.footer{{margin-top:auto;padding-top:26px;border-top:1px solid rgba(255,255,255,0.12);display:flex;justify-content:space-between;align-items:center;font-size:26px;color:#8c96a6;letter-spacing:1px;}}
</style></head><body>
<div class="frame">
  <div class="eyebrow">{eyebrow}</div>
  <h1>{title}</h1>
  <ul>{bullets_html}</ul>
  <div class="callout">{callout}</div>
  <div class="footer"><span>{footer_left}</span><span>{footer_right}</span></div>
</div>
</body></html>"""


SAMPLE_CONFIG = {
    "cover": {
        "bg_image": "/abs/path/to/book_cover_base.jpg",
        "out_dir": "/abs/path/to/封面成图",
        "file_prefix": "替死账本_书封",
        "title": "替死账本",
        "author": "林听风",
        "eyebrow": "法务审计 · 硬核悬疑商战",
        "code_badge": "FILE NO. 4099-B",
        "subtitle": "假屏转来六千二百万 · 死人手心却少六百万",
        "bottom_left_line1": "九十秒密室锁死，她不碰凶器只拍传票",
        "bottom_left_line2": "十笔死账 · 三层终极反转",
    },
    "xhs_cards": [
        {
            "kind": "cover",
            "bg_image": "/abs/path/to/xhs_bg.jpg",
            "out_png": "/abs/path/to/A01_P1_封面.png",
            "tag": "高智商法务悬疑",
            "headline_size_px": 64,
            "headline_lines": ["暴雨夜推门见尸", "电脑刚转6200万", "警察90秒破门"],
            "subline": "她没砸门也没碰凶器，隔着袖口拍下死人掌心一张沾血传票——整整少了600万。",
            "footer_left": "《替死账本》｜硬核商战悬疑",
            "footer_right": "01 / 04",
        },
        {
            "kind": "slide",
            "out_png": "/abs/path/to/A01_P4_钩子.png",
            "eyebrow": "CASE 01 / 19小时纯程序反杀",
            "title": "人脸核验通过？她一眼盯出 3 年前的死窟窿",
            "bullets_html": [
                "审讯第 19 小时，协查回执写着后台<span class=\"hl\">人脸比对通过</span>。",
                "她视线钉死证件有效期：<span class=\"hl\">2013.06.14—2023.06.14</span>——三年前早已挂失作废！"
            ],
            "callout_html": "《替死账本》连载已启｜评论区扣「600万」蹲前 6 章试读！",
            "footer_left": "《替死账本》｜硬核法务审计悬疑商战",
            "footer_right": "04 / 04",
        },
    ],
}


def main() -> int:
    ap = argparse.ArgumentParser(description="零 PIL 依赖的小说商业书封与小红书切片渲染脚本")
    ap.add_argument("--config", help="JSON 渲染配置文件路径")
    ap.add_argument("--print-sample-config", action="store_true", help="打印标准 JSON 配置模板")
    args = ap.parse_args()

    if args.print_sample_config:
        print(json.dumps(SAMPLE_CONFIG, ensure_ascii=False, indent=2))
        return 0
    if not args.config:
        ap.error("请提供 --config <json路径> 或使用 --print-sample-config")

    cfg = json.loads(Path(args.config).expanduser().read_text(encoding="utf-8"))
    chrome = find_chrome()
    outputs: list[str] = []

    if "cover" in cfg and cfg["cover"]:
        c = cfg["cover"]
        out_dir = Path(c["out_dir"]).expanduser().resolve()
        prefix = c.get("file_prefix", f"{c['title']}_书封")
        png_900 = out_dir / f"{prefix}_900x1200.png"
        jpg_900 = out_dir / f"{prefix}_900x1200.jpg"
        jpg_600 = out_dir / f"{prefix}_600x800.jpg"
        render_html_to_png(chrome, build_cover_html(c), 900, 1200, png_900)
        convert_with_sips(png_900, jpg_900, 900, 1200, quality=92)
        convert_with_sips(png_900, jpg_600, 600, 800, quality=92)
        outputs.extend([str(jpg_600), str(jpg_900), str(png_900)])

    for card in cfg.get("xhs_cards", []):
        out_png = Path(card["out_png"]).expanduser().resolve()
        if card.get("kind") == "cover":
            html_str = build_xhs_cover_html(card)
        else:
            html_str = build_xhs_slide_html(card)
        render_html_to_png(chrome, html_str, 1080, 1440, out_png)
        outputs.append(str(out_png))

    print(json.dumps({"rendered": outputs, "count": len(outputs)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
