#!/usr/bin/env python3
"""FDE 产品介绍页构建脚本。

输入: tools/fde_src/<sub>/项目介绍.md + img/*.png   (源: mini ~/vscode_space/dify/<proj>/mini-*/docs/, rsync 同步)
输出: fde/<slug>/index.html          (统一模板: hero + 正文 + 灯箱 + 申请试用弹窗 + 上下篇)
      fde/<slug>/img/*.webp          (PNG→WebP q82, >1440px 等比缩宽)

用法: python3 tools/build_fde_docs.py
依赖: python3 -c "import markdown, PIL"  (本机已装 markdown 3.7 / PIL 12.2)
"""
import re
import shutil
import sys
from pathlib import Path

import markdown
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "fde_src"
OUT = ROOT / "fde"

# 顺序即 prev/next 顺序, 也是导航页分组顺序
# slug=URL 目录名; sub=演示域名前缀; path=演示路径; ico/hue=导航页同款图标与分组色
PROJECTS = [
    {"slug": "erp",          "sub": "fde-erp",        "path": "/",    "ico": "erp",    "hue": "#2563eb", "ai": False, "group": "外贸 · 零售 · 业财"},
    {"slug": "shop",         "sub": "fde-shop",       "path": "/",    "ico": "shop",   "hue": "#2563eb", "ai": False, "group": "外贸 · 零售 · 业财"},
    {"slug": "tms",          "sub": "fde-tms",        "path": "/",    "ico": "tms",    "hue": "#2563eb", "ai": False, "group": "外贸 · 零售 · 业财"},
    {"slug": "fmcg",         "sub": "fde-fmcg",       "path": "/",    "ico": "fmcg",   "hue": "#2563eb", "ai": False, "group": "外贸 · 零售 · 业财"},
    {"slug": "fin",          "sub": "fde-fin",        "path": "/",    "ico": "fin",    "hue": "#2563eb", "ai": False, "group": "外贸 · 零售 · 业财"},
    {"slug": "console",      "sub": "fde-console",    "path": "/",    "ico": "erpf",   "hue": "#2563eb", "ai": False, "group": "外贸 · 零售 · 业财"},
    {"slug": "mes",          "sub": "fde-mes",        "path": "/",    "ico": "mes",    "hue": "#0d9488", "ai": False, "group": "制造 · 工程 · 行业纵深"},
    {"slug": "semi",         "sub": "fde-semi",       "path": "/",    "ico": "semi",   "hue": "#0d9488", "ai": False, "group": "制造 · 工程 · 行业纵深"},
    {"slug": "apparel",      "sub": "fde-apparel",    "path": "/",    "ico": "ap",     "hue": "#0d9488", "ai": False, "group": "制造 · 工程 · 行业纵深"},
    {"slug": "pm",           "sub": "fde-pm",         "path": "/",    "ico": "pm",     "hue": "#0d9488", "ai": False, "group": "制造 · 工程 · 行业纵深"},
    {"slug": "law",          "sub": "fde-law",        "path": "/",    "ico": "law",    "hue": "#7c3aed", "ai": False, "group": "专业服务 · 生活服务"},
    {"slug": "law-pro",      "sub": "fde-law-pro",    "path": "/",    "ico": "lawpro", "hue": "#7c3aed", "ai": False, "group": "专业服务 · 生活服务"},
    {"slug": "edu",          "sub": "fde-edu",        "path": "/",    "ico": "edu",    "hue": "#7c3aed", "ai": False, "group": "专业服务 · 生活服务"},
    {"slug": "hr",           "sub": "fde-hr",         "path": "/",    "ico": "hr",     "hue": "#7c3aed", "ai": False, "group": "专业服务 · 生活服务"},
    {"slug": "rst",          "sub": "fde-rst",        "path": "/ui",  "ico": "rst",    "hue": "#7c3aed", "ai": False, "group": "专业服务 · 生活服务"},
    {"slug": "palantir",     "sub": "fde-palantir",   "path": "/ui",  "ico": "rstp",   "hue": "#7c3aed", "ai": False, "group": "专业服务 · 生活服务"},
    {"slug": "trade",        "sub": "fde-trade",      "path": "/",    "ico": "erp",    "hue": "#d97706", "ai": True,  "group": "AI 增强版"},
    {"slug": "law-pro-ai",   "sub": "fde-law-pro-ai", "path": "/",    "ico": "lawpro", "hue": "#d97706", "ai": True,  "group": "AI 增强版"},
    {"slug": "shop-ai",      "sub": "fde-shop-ai",    "path": "/",    "ico": "shop",   "hue": "#d97706", "ai": True,  "group": "AI 增强版"},
    {"slug": "hr-ai",        "sub": "fde-hr-ai",      "path": "/",    "ico": "hr",     "hue": "#d97706", "ai": True,  "group": "AI 增强版"},
    {"slug": "palantir-ai",  "sub": "fde-palantir-ai","path": "/ui",  "ico": "rstp",   "hue": "#d97706", "ai": True,  "group": "AI 增强版"},
]

ICONS = {
    "_default": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/>',
    "erp": '<circle cx="12" cy="12" r="10"/><path d="M2 12h20"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "shop": '<circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/>',
    "tms": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.62l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    "fmcg": '<path d="M16.5 9.4 7.55 4.24"/><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><path d="M3.29 7 12 12l8.71-5"/><path d="M12 22V12"/>',
    "erpf": '<path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"/><path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/><path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"/><path d="M10 6h4"/><path d="M10 10h4"/><path d="M10 14h4"/><path d="M10 18h4"/>',
    "mes": '<path d="M2 20a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8l-7 5V8l-7 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z"/><path d="M17 18h1"/><path d="M12 18h1"/><path d="M7 18h1"/>',
    "semi": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v2"/><path d="M15 2v2"/><path d="M9 20v2"/><path d="M15 20v2"/><path d="M2 9h2"/><path d="M2 15h2"/><path d="M20 9h2"/><path d="M20 15h2"/>',
    "ap": '<path d="M20.38 3.46 16 2a4 4 0 0 1-8 0L3.62 3.46a2 2 0 0 0-1.34 2.23l.58 3.47a1 1 0 0 0 .99.84H6v10c0 1.1.9 2 2 2h8a2 2 0 0 0 2-2V10h2.15a1 1 0 0 0 .99-.84l.58-3.47a2 2 0 0 0-1.34-2.23z"/>',
    "rst": '<path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/>',
    "rstp": '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.59 13.51 6.83 3.98"/><path d="m15.41 6.51-6.82 3.98"/>',
    "law": '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
    "lawpro": '<path d="m14.5 12.5-8 8a2.119 2.119 0 1 1-3-3l8-8"/><path d="m16 16 6-6"/><path d="m8 8 6-6"/><path d="m9 7 8 8"/><path d="m21 11-8-8"/>',
    "edu": '<path d="M21.42 10.922a1 1 0 0 0-.019-1.838L12.83 5.18a2 2 0 0 0-1.66 0L2.6 9.08a1 1 0 0 0 0 1.832l8.57 3.908a2 2 0 0 0 1.66 0z"/><path d="M22 10v6"/><path d="M6 12.5V16a6 3 0 0 0 12 0v-3.5"/>',
    "fin": '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8"/><path d="M16 14h.01"/><path d="M12 14h.01"/><path d="M8 14h.01"/><path d="M16 18h.01"/><path d="M12 18h.01"/><path d="M8 18h.01"/>',
    "hr": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "pm": '<path d="M2 18a1 1 0 0 0 1 1h18a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1H3a1 1 0 0 0-1 1Z"/><path d="M10 10V5a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v5"/><path d="M4 15v-3a6 6 0 0 1 6-6"/><path d="M14 6a6 6 0 0 1 6 6v3"/>',
}

# 统一申请试用邮件模板(与导航页一致)
TPL = """收件：39189996@qq.com
主题：FDE 行业中台 · 申请试用

您好！

我在 chcc.blog「FDE 项目集合」看到了行业数字化中台在线演示，希望申请试用，并了解完整版功能与报价。

【关注的系统】（保留关注的，删掉其余即可）
□ 外贸业务中台      □ 电商运营中台      □ 物流货代中台
□ 快消分销中台      □ 业财一体中台      □ 全模块 ERP
□ 智能产线中台      □ 半导体封测中台    □ 服装行业中台
□ 建筑工程中台      □ 律所业务中台      □ 智能律所 Pro
□ 智能教务中台      □ 智能招聘中台      □ 餐饮连锁中台
□ 餐饮 Palantir 版  □ AI 增强版（外贸/律所/电商/招聘/餐饮）

【我的信息】
公司 / 团队：
姓名 / 职务：
电话 / 微信：
期望试用范围与人数：

谢谢！"""

PAGE_TMPL = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>@@TITLE@@ · FDE 行业数字化中台</title>
<meta name="description" content="@@TAGLINE_PLAIN@@">
<meta property="og:type" content="article">
<meta property="og:title" content="@@TITLE@@ · FDE 行业数字化中台">
<meta property="og:description" content="@@TAGLINE_PLAIN@@">
<meta property="og:url" content="https://chcc.blog/fde/@@SLUG@@/">
<meta property="og:image" content="https://chcc.blog/fde/@@SLUG@@/@@OGIMG@@">
<meta name="theme-color" content="#1d4ed8">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%231d4ed8'/%3E%3Ctext x='32' y='44' font-size='34' font-weight='700' font-family='PingFang SC,sans-serif' fill='%23fff' text-anchor='middle'%3EF%3C/text%3E%3C/svg%3E">
<style>
  :root {
    --bg:#f1f5f9; --card:#fff; --line:#e2e8f0; --line-2:#cbd5e1;
    --txt:#0f172a; --muted:#64748b; --faint:#94a3b8;
    --accent:#1d4ed8; --accent-soft:#eff6ff; --hue:#@@HUE@@;
    --r:12px; --r-sm:8px; --sh:0 1px 2px rgba(15,23,42,.05),0 4px 16px rgba(15,23,42,.05);
  }
  * { box-sizing:border-box; margin:0; padding:0; }
  body { font:14px/1.6 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif; background:var(--bg); color:var(--txt); min-height:100vh; }

  /* ===== 顶栏 ===== */
  .topbar { position:sticky; top:0; z-index:100; height:56px; background:rgba(255,255,255,.88); backdrop-filter:blur(10px);
    border-bottom:1px solid var(--line); display:flex; align-items:center; gap:14px; padding:0 26px; }
  .brand { display:flex; align-items:center; gap:11px; text-decoration:none; color:var(--txt); }
  .brand .mark { width:34px; height:34px; border-radius:9px; background:linear-gradient(135deg,#2563eb,#1e3a8a); color:#fff;
    display:flex; align-items:center; justify-content:center; font-size:16px; font-weight:700; box-shadow:0 2px 8px rgba(29,78,216,.3); }
  .brand b { display:block; font-size:14.5px; line-height:1.25; }
  .brand small { display:block; font-size:11px; color:var(--muted); }
  .topbar-meta { margin-left:auto; display:flex; align-items:center; gap:10px; }
  a.back { font-size:12.5px; color:var(--muted); text-decoration:none; border:1px solid var(--line-2); border-radius:var(--r-sm);
    padding:5px 12px; transition:all .15s; white-space:nowrap; }
  a.back:hover { color:var(--accent); border-color:#93c5fd; background:var(--accent-soft); }
  .tb-trial { appearance:none; border:none; cursor:pointer; font:inherit; font-size:12.5px; font-weight:650; color:#fff;
    background:linear-gradient(135deg,#2563eb,#1d4ed8); border-radius:var(--r-sm); padding:6px 14px; transition:filter .15s; white-space:nowrap; }
  .tb-trial:hover { filter:brightness(1.08); }

  /* ===== Hero ===== */
  .hero { background:linear-gradient(160deg,#0b1220,#101a30); color:#fff; padding:34px 26px 36px; position:relative; overflow:hidden; }
  .hero::before { content:""; position:absolute; right:-120px; top:-140px; width:420px; height:420px; border-radius:50%;
    background:radial-gradient(circle,color-mix(in srgb,var(--hue) 34%,transparent),transparent 65%); pointer-events:none; }
  .hero::after { content:""; position:absolute; left:-90px; bottom:-180px; width:360px; height:360px; border-radius:50%;
    background:radial-gradient(circle,color-mix(in srgb,var(--hue) 18%,transparent),transparent 65%); pointer-events:none; }
  .hero-in { max-width:940px; margin:0 auto; position:relative; }
  .h-title { display:flex; gap:18px; align-items:flex-start; }
  .h-ico { width:58px; height:58px; border-radius:14px; flex-shrink:0; display:flex; align-items:center; justify-content:center;
    color:#fff; background:color-mix(in srgb,var(--hue) 26%,rgba(255,255,255,.06));
    border:1px solid color-mix(in srgb,var(--hue) 55%,rgba(255,255,255,.2)); box-shadow:0 6px 20px color-mix(in srgb,var(--hue) 40%,transparent); }
  .h-ico svg { width:28px; height:28px; fill:none; stroke:currentColor; stroke-width:1.8; stroke-linecap:round; stroke-linejoin:round; }
  .hero h1 { font-size:24px; font-weight:700; letter-spacing:.01em; line-height:1.3; }
  .hero .tagline { margin-top:7px; font-size:13.5px; color:#a8b7cf; line-height:1.7; }
  .hero .tagline b { color:#dbe6f5; font-weight:650; }
  .hero-chips { display:flex; gap:10px; margin-top:18px; flex-wrap:wrap; }
  .chip { font-size:12px; color:#c3d0e4; background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.14);
    border-radius:999px; padding:5px 13px; white-space:nowrap; }
  .chip b { color:#fff; font-weight:650; }
  .chip.ai { color:#fcd34d; border-color:rgba(252,211,77,.35); }
  .hero-cta { display:flex; align-items:center; gap:12px; margin-top:22px; flex-wrap:wrap; }
  .btn-demo { display:inline-flex; align-items:center; gap:8px; text-decoration:none; font-size:14.5px; font-weight:650; color:#fff;
    background:linear-gradient(135deg,#16a34a,#15803d); border-radius:10px; padding:11px 26px;
    box-shadow:0 4px 14px rgba(22,163,74,.38); transition:transform .15s,box-shadow .15s; }
  .btn-demo:hover { transform:translateY(-2px); box-shadow:0 8px 22px rgba(22,163,74,.42); }
  .btn-trial { appearance:none; border:none; cursor:pointer; font:inherit; font-size:14.5px; font-weight:650; color:#fff;
    background:linear-gradient(135deg,#2563eb,#1d4ed8); border-radius:10px; padding:11px 26px;
    box-shadow:0 4px 14px rgba(37,99,235,.4); transition:transform .15s,box-shadow .15s; }
  .btn-trial:hover { transform:translateY(-2px); box-shadow:0 8px 22px rgba(37,99,235,.45); }
  .cta-note { font-size:12.5px; color:#8fa3c0; }

  /* ===== 正文 ===== */
  main { max-width:960px; margin:0 auto; padding:26px 22px 10px; position:relative; }
  .prose { background:var(--card); border:1px solid var(--line); border-radius:var(--r); padding:34px 40px 30px;
    box-shadow:var(--sh); overflow:hidden; }
  .prose h2 { font-size:19px; font-weight:700; margin:34px 0 14px; padding-left:12px; border-left:4px solid var(--hue); letter-spacing:.01em; }
  .prose h2:first-child { margin-top:0; }
  .prose h3 { font-size:15.5px; font-weight:650; margin:24px 0 10px; }
  .prose p { margin:10px 0; font-size:14px; line-height:1.85; color:#1e293b; }
  .prose strong { color:var(--txt); }
  .prose ul { margin:10px 0 10px 20px; }
  .prose li { font-size:14px; line-height:1.8; color:#1e293b; margin:4px 0; }
  .tw { overflow-x:auto; margin:14px 0; border-radius:10px; border:1px solid var(--line); }
  .prose table { width:100%; border-collapse:collapse; font-size:13px; background:#fff; }
  .prose th { background:var(--accent-soft); color:#1e3a8a; font-weight:650; text-align:left; white-space:nowrap; }
  .prose th, .prose td { border:none; border-bottom:1px solid var(--line); border-right:1px solid var(--line); padding:9px 12px; line-height:1.6; vertical-align:top; }
  .prose th:last-child, .prose td:last-child { border-right:none; }
  .prose tr:last-child td { border-bottom:none; }
  .prose tr:nth-child(even) td { background:#f8fafc; }
  .prose pre { background:#0f172a; color:#c9dcf5; padding:16px 18px; border-radius:10px; overflow:auto;
    font-size:12px; line-height:1.6; margin:14px 0; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; }
  .prose pre code { background:none; padding:0; }
  .prose hr { border:none; border-top:1px dashed var(--line-2); margin:28px 0 6px; }
  .prose .shot { margin:16px 0 22px; border:1px solid var(--line); border-radius:10px; overflow:hidden;
    box-shadow:var(--sh); cursor:zoom-in; transition:box-shadow .15s,transform .15s; }
  .prose .shot:hover { box-shadow:0 4px 10px rgba(15,23,42,.08),0 14px 34px rgba(15,23,42,.12); }
  .prose .shot img { display:block; width:100%; height:auto; }
  .prose > p:last-child em, .prose em { color:var(--muted); }

  /* ===== 上一篇/下一篇 ===== */
  .pn { display:flex; gap:12px; margin-top:16px; }
  .pn-card { flex:1; min-width:0; display:flex; flex-direction:column; gap:2px; text-decoration:none; color:var(--txt);
    background:var(--card); border:1px solid var(--line); border-radius:var(--r); padding:13px 16px;
    box-shadow:var(--sh); transition:transform .15s,border-color .15s,box-shadow .15s; }
  .pn-card:hover { transform:translateY(-2px); border-color:var(--accent); box-shadow:0 8px 22px rgba(15,23,42,.1); }
  .pn-card small { font-size:11px; color:var(--faint); }
  .pn-card b { font-size:13.5px; font-weight:650; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .pn-card.next { text-align:right; }
  .pn-card.ghost { visibility:hidden; }

  /* ===== CTA band ===== */
  .cta-band { margin:18px 0 20px; background:linear-gradient(135deg,#0b1220,#14243f); color:#fff; border-radius:var(--r);
    padding:28px 30px; text-align:center; position:relative; overflow:hidden; }
  .cta-band::before { content:""; position:absolute; right:-80px; top:-110px; width:300px; height:300px; border-radius:50%;
    background:radial-gradient(circle,color-mix(in srgb,var(--hue) 30%,transparent),transparent 65%); pointer-events:none; }
  .cta-band h3 { font-size:17px; font-weight:700; position:relative; }
  .cta-band p { margin-top:6px; font-size:13px; color:#9fb2cd; position:relative; }
  .cta-actions { margin-top:18px; display:flex; gap:12px; justify-content:center; flex-wrap:wrap; position:relative; }

  footer { text-align:center; font-size:12px; color:var(--faint); padding:8px 20px 78px; }
  footer a { color:var(--muted); }
  footer b { color:var(--muted); font-weight:600; }

  /* ===== 灯箱 ===== */
  .lb { position:fixed; inset:0; z-index:400; background:rgba(8,12,22,.92); display:none; align-items:center; justify-content:center; padding:24px; }
  .lb.open { display:flex; }
  .lb img { max-width:100%; max-height:88vh; border-radius:8px; box-shadow:0 24px 80px rgba(0,0,0,.6); }
  .lb-x { position:absolute; right:18px; top:14px; appearance:none; border:none; background:none; color:#cbd5e1; font-size:26px; cursor:pointer; width:40px; height:40px; border-radius:10px; }
  .lb-x:hover { background:rgba(255,255,255,.1); color:#fff; }
  .lb-nav { position:absolute; top:50%; transform:translateY(-50%); appearance:none; border:none; cursor:pointer;
    width:44px; height:44px; border-radius:50%; background:rgba(255,255,255,.12); color:#e2e8f0; font-size:18px; transition:background .15s; }
  .lb-nav:hover { background:rgba(255,255,255,.24); }
  .lb-prev { left:16px; } .lb-next { right:16px; }
  .lb-cap { position:absolute; left:0; right:0; bottom:16px; text-align:center; color:#94a3b8; font-size:12.5px; }

  /* ===== 申请试用弹窗 ===== */
  .fab { position:fixed; right:22px; bottom:22px; z-index:200; appearance:none; border:none; cursor:pointer;
    font:inherit; font-size:13.5px; font-weight:650; color:#fff; background:linear-gradient(135deg,#2563eb,#1d4ed8);
    border-radius:999px; padding:12px 22px; box-shadow:0 6px 20px rgba(37,99,235,.45);
    display:flex; align-items:center; gap:8px; transition:transform .15s,box-shadow .15s; }
  .fab:hover { transform:translateY(-2px); box-shadow:0 10px 26px rgba(37,99,235,.5); }
  .modal { position:fixed; inset:0; z-index:300; background:rgba(15,23,42,.55); backdrop-filter:blur(3px);
    display:none; align-items:flex-start; justify-content:center; padding:6vh 16px 16px; overflow:auto; }
  .modal.open { display:flex; }
  .modal-card { background:#fff; border-radius:16px; max-width:560px; width:100%; padding:26px 26px 22px;
    box-shadow:0 24px 64px rgba(15,23,42,.35); position:relative; animation:pop .18s ease-out; }
  @keyframes pop { from { transform:translateY(10px) scale(.98); opacity:0; } to { transform:none; opacity:1; } }
  .modal-card h4 { font-size:17px; font-weight:700; display:flex; align-items:center; gap:9px; }
  .modal-card h4 .dot { width:8px; height:8px; border-radius:50%; background:var(--accent); box-shadow:0 0 0 4px var(--accent-soft); }
  .modal-card .lead { margin-top:10px; font-size:14px; }
  .modal-card .lead b { color:var(--accent); font-size:15px; }
  .modal-card .sub { margin-top:4px; font-size:12px; color:var(--muted); }
  .tpl { margin-top:14px; background:#f8fafc; border:1px solid var(--line); border-radius:10px; padding:13px 14px;
    font:12px/1.7 ui-monospace,SFMono-Regular,Menlo,monospace; color:#334155; white-space:pre-wrap; word-break:break-word; max-height:300px; overflow:auto; }
  .modal-actions { display:flex; gap:10px; margin-top:14px; flex-wrap:wrap; }
  .btn-copy { appearance:none; border:none; cursor:pointer; font:inherit; font-size:13px; font-weight:650; color:#fff;
    background:linear-gradient(135deg,#2563eb,#1d4ed8); border-radius:9px; padding:9px 18px; transition:filter .15s; }
  .btn-copy:hover { filter:brightness(1.08); }
  .btn-copy.ok { background:linear-gradient(135deg,#16a34a,#15803d); }
  .btn-mail { appearance:none; cursor:pointer; font:inherit; font-size:13px; font-weight:600; color:var(--accent);
    background:#fff; border:1px solid #93c5fd; border-radius:9px; padding:9px 18px; text-decoration:none; transition:background .15s; }
  .btn-mail:hover { background:var(--accent-soft); }
  .modal-close { position:absolute; right:14px; top:14px; appearance:none; border:none; background:none; cursor:pointer;
    font-size:18px; color:var(--faint); width:30px; height:30px; border-radius:8px; }
  .modal-close:hover { background:#f1f5f9; color:var(--txt); }

  @media(max-width:720px) {
    .topbar { padding:0 14px; } .brand small { display:none; }
    .hero { padding:26px 16px 28px; } .h-title { gap:12px; } .h-ico { width:46px; height:46px; border-radius:12px; } .h-ico svg { width:22px; height:22px; }
    .hero h1 { font-size:20px; }
    main { padding:18px 12px 6px; } .prose { padding:22px 16px 20px; }
    .prose th, .prose td { padding:7px 9px; }
    .pn { flex-direction:column; }
    .cta-band { padding:22px 16px; }
    .fab { right:14px; bottom:14px; }
    .modal-card { padding:20px 16px 16px; }
    .lb-nav { width:36px; height:36px; } .lb-prev { left:8px; } .lb-next { right:8px; }
  }
</style>
</head>
<body>

<header class="topbar">
  <a class="brand" href="/fde/">
    <div class="mark">F</div>
    <div><b>FDE 项目集合</b><small>@@GROUP@@ · 产品介绍</small></div>
  </a>
  <div class="topbar-meta">
    <button class="tb-trial" onclick="openTrial()">📝 申请试用</button>
    <a class="back" href="/fde/">← 返回导航</a>
  </div>
</header>

<section class="hero">
  <div class="hero-in">
    <div class="h-title">
      <div class="h-ico"><svg viewBox="0 0 24 24">@@ICON@@</svg></div>
      <div>
        <h1>@@TITLE@@</h1>
        <p class="tagline">@@TAGLINE_HTML@@</p>
      </div>
    </div>
    <div class="hero-chips">
      <span class="chip">@@GROUP@@</span>
      <span class="chip">演示 <b>@@SUB@@.chcc.blog</b></span>
      @@AI_CHIP@@
      <span class="chip">统一账号 <b>demo</b></span>
      <span class="chip">会话 12 小时</span>
    </div>
    <div class="hero-cta">
      <a class="btn-demo" href="@@DEMO_URL@@" target="_blank" rel="noopener">▶ 在线演示</a>
      <button class="btn-trial" onclick="openTrial()">📝 申请试用</button>
      <span class="cta-note">演示数据为模拟数据 · 完整版功能与报价请申请试用</span>
    </div>
  </div>
</section>

<main>
<article class="prose">
@@CONTENT@@
</article>

<nav class="pn">
  @@PREV@@
  @@NEXT@@
</nav>

<section class="cta-band">
  <h3>这套系统适合您的业务？</h3>
  <p>在线演示可直接体验全部功能，申请试用可获取完整版功能清单与报价。</p>
  <div class="cta-actions">
    <a class="btn-demo" href="@@DEMO_URL@@" target="_blank" rel="noopener">▶ 立即在线演示</a>
    <button class="btn-trial" onclick="openTrial()">📝 申请试用</button>
  </div>
</section>
</main>

<footer>
  FDE 演示环境 · 统一演示账号 <b>demo</b> · <a href="/fde/">FDE 项目集合</a> · <a href="https://chcc.blog/">chcc.blog</a>
</footer>

<button class="fab" onclick="openTrial()">📝 申请试用</button>

<div class="lb" id="lb" role="dialog" aria-modal="true" aria-label="截图预览">
  <button class="lb-x" onclick="lbClose()" aria-label="关闭">✕</button>
  <button class="lb-nav lb-prev" onclick="lbStep(-1,event)" aria-label="上一张">←</button>
  <img id="lbimg" alt="">
  <button class="lb-nav lb-next" onclick="lbStep(1,event)" aria-label="下一张">→</button>
  <div class="lb-cap" id="lbcap"></div>
</div>

<div class="modal" id="trial" role="dialog" aria-modal="true" aria-labelledby="trial-title">
  <div class="modal-card">
    <button class="modal-close" onclick="closeTrial()" aria-label="关闭">✕</button>
    <h4 id="trial-title"><span class="dot"></span>申请试用 · @@TITLE@@</h4>
    <p class="lead">请发邮件到 <b>39189996@qq.com</b></p>
    <p class="sub">复制下方邮件模板，填好公司与联系方式发送即可，我们会在 1 个工作日内回复。</p>
    <div class="tpl" id="tpl"></div>
    <div class="modal-actions">
      <button class="btn-copy" id="btnCopy" onclick="copyTpl()">📋 一键复制邮件模板</button>
      <a class="btn-mail" id="btnMail" href="mailto:39189996@qq.com">✉️ 直接写邮件</a>
    </div>
  </div>
</div>

<script>
const TITLE = @@TITLE_JS@@;
const SUBJECT = "FDE 行业中台 · 申请试用：" + TITLE;
const TPL = @@TPL_JS@@;

document.getElementById("tpl").textContent = TPL;
document.getElementById("btnMail").href =
  "mailto:39189996@qq.com?subject=" + encodeURIComponent(SUBJECT) +
  "&body=" + encodeURIComponent(TPL);

const trial = document.getElementById("trial");
function openTrial() { trial.classList.add("open"); document.body.style.overflow = "hidden"; }
function closeTrial() { trial.classList.remove("open"); document.body.style.overflow = ""; }
trial.addEventListener("click", e => { if (e.target === trial) closeTrial(); });

async function copyTpl() {
  const btn = document.getElementById("btnCopy");
  let ok = false;
  try { await navigator.clipboard.writeText(TPL); ok = true; }
  catch (e) {
    const ta = document.createElement("textarea");
    ta.value = TPL; ta.style.position = "fixed"; ta.style.opacity = "0";
    document.body.appendChild(ta); ta.select();
    try { ok = document.execCommand("copy"); } catch (_) {}
    ta.remove();
  }
  if (ok) {
    btn.textContent = "✓ 已复制，去邮箱粘贴发送"; btn.classList.add("ok");
    setTimeout(() => { btn.textContent = "📋 一键复制邮件模板"; btn.classList.remove("ok"); }, 2500);
  }
}

/* ===== 灯箱 ===== */
const shots = [...document.querySelectorAll(".shot img")];
const lb = document.getElementById("lb"), lbimg = document.getElementById("lbimg"), lbcap = document.getElementById("lbcap");
let cur = 0;
function lbShow(i) {
  cur = (i + shots.length) % shots.length;
  const s = shots[cur];
  lbimg.src = s.currentSrc || s.src;
  lbcap.textContent = (s.alt || "") + " · " + (cur + 1) + "/" + shots.length;
  lb.classList.add("open"); document.body.style.overflow = "hidden";
}
function lbClose() { lb.classList.remove("open"); document.body.style.overflow = ""; }
function lbStep(d, e) { e && e.stopPropagation(); lbShow(cur + d); }
shots.forEach((img, i) => img.addEventListener("click", () => lbShow(i)));
lb.addEventListener("click", e => { if (e.target === lb || e.target === lbimg) lbClose(); });
document.addEventListener("keydown", e => {
  if (e.key === "Escape") { lbClose(); closeTrial(); }
  if (lb.classList.contains("open")) {
    if (e.key === "ArrowLeft") lbShow(cur - 1);
    if (e.key === "ArrowRight") lbShow(cur + 1);
  }
});
</script>
</body>
</html>
"""

PN_PREV = '<a class="pn-card prev" href="@@URL@@"><small>← 上一篇</small><b>@@T@@</b></a>'
PN_NEXT = '<a class="pn-card next" href="@@URL@@"><small>下一篇 →</small><b>@@T@@</b></a>'
PN_GHOST = '<span class="pn-card ghost" aria-hidden="true"></span>'


def split_head(md_text: str):
    """去掉开头的 # 标题 / > 标语 / ---, 返回 (title, tagline, body_md)。"""
    lines = md_text.splitlines()
    title = lines[0].lstrip("#").strip() if lines else ""
    i, tagline = 1, ""
    while i < len(lines):
        s = lines[i].strip()
        if not s or s.startswith(">") or s == "---":
            if s.startswith(">"):
                tagline += s.lstrip("> ").strip()
            i += 1
            continue
        break
    return title, tagline, "\n".join(lines[i:])


def convert_images(slug: str, outdir: Path):
    """PNG/JPG → WebP q82, >1440px 等比缩宽; 返回 {stem: (w,h)}。"""
    srcdir = SRC / slug / "img"
    dstdir = outdir / "img"
    dstdir.mkdir(parents=True, exist_ok=True)
    dims = {}
    for p in sorted(srcdir.iterdir()):
        if p.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            continue
        im = Image.open(p)
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGB")
        if im.width > 1440:
            im = im.resize((1440, round(im.height * 1440 / im.width)), Image.LANCZOS)
        out = dstdir / (p.stem + ".webp")
        im.save(out, "WEBP", quality=82, method=6)
        dims[p.stem] = im.size
    return dims


def process_content(html: str, dims: dict, slug: str) -> str:
    """图片 → .shot figure(webp+尺寸+lazy), 表格 → 横向滚动容器。"""
    missing = []

    def img_repl(m):
        tag, alt = m.group(0), ""
        am = re.search(r'alt="([^"]*)"', tag)
        if am:
            alt = am.group(1)
        sm = re.search(r'src="img/([^"]+)"', tag)
        if not sm:
            return tag
        stem = sm.group(1).rsplit(".", 1)[0]
        if stem not in dims:
            missing.append(stem)
        w, h = dims.get(stem, (1280, 720))
        return (f'<figure class="shot"><img src="img/{stem}.webp" alt="{alt}" '
                f'width="{w}" height="{h}" loading="lazy" decoding="async"></figure>')

    html = re.sub(r"<img[^>]*src=\"img/[^\"]+\"[^>]*/?>", img_repl, html)
    html = re.sub(r"<table>", '<div class="tw"><table>', html)
    html = re.sub(r"</table>", "</table></div>", html)
    if missing:
        print(f"  ⚠️ [{slug}] 文档引用但未找到图片: {sorted(set(missing))}")
    return html


def pn_card(tpl: str, p: dict, title: str) -> str:
    return tpl.replace("@@URL@@", f"/fde/{p['slug']}/").replace("@@T@@", title)


def main():
    titles = {}
    # 第一遍: 先转换全部图片并拿标题(供 prev/next)
    for p in PROJECTS:
        sub = p["slug"]
        src_md = SRC / sub / "项目介绍.md"
        if not src_md.exists():
            sys.exit(f"❌ 缺少源文档: {src_md}")
        title, tagline, body = split_head(src_md.read_text(encoding="utf-8"))
        p["title"], p["tagline"] = title, tagline
        titles[p["slug"]] = title
        outdir = OUT / p["slug"]
        if outdir.exists():
            shutil.rmtree(outdir)
        outdir.mkdir(parents=True)
        p["dims"] = convert_images(sub, outdir)

    total_kb = 0
    for idx, p in enumerate(PROJECTS):
        title, tagline = p["title"], p["tagline"]
        src_md = SRC / p["slug"] / "项目介绍.md"
        _, _, body_md = split_head(src_md.read_text(encoding="utf-8"))
        content = markdown.markdown(body_md, extensions=["tables", "fenced_code"])
        content = process_content(content, p["dims"], p["slug"])

        og = ""
        if p["dims"]:
            first = sorted(p["dims"])[0]
            og = f"img/{first}.webp"

        prev_p = PROJECTS[idx - 1] if idx > 0 else None
        next_p = PROJECTS[idx + 1] if idx < len(PROJECTS) - 1 else None
        html = (PAGE_TMPL
                .replace("@@TITLE@@", title)
                .replace("@@TITLE_JS@@", repr(title))
                .replace("@@TPL_JS@@", repr(TPL))
                .replace("@@TAGLINE_PLAIN@@", tagline.replace("**", "").replace("`", ""))
                .replace("@@TAGLINE_HTML@@", re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", tagline))
                .replace("@@SLUG@@", p["slug"])
                .replace("@@OGIMG@@", og)
                .replace("@@HUE@@", p["hue"].lstrip("#"))
                .replace("@@ICON@@", ICONS.get(p["ico"], ICONS["_default"]))
                .replace("@@GROUP@@", p["group"])
                .replace("@@SUB@@", p["sub"])
                .replace("@@AI_CHIP@@", '<span class="chip ai">🤖 AI 增强</span>' if p["ai"] else "")
                .replace("@@DEMO_URL@@", f"https://{p['sub']}.chcc.blog{p['path']}")
                .replace("@@PREV@@", pn_card(PN_PREV, prev_p, titles[prev_p["slug"]]) if prev_p else PN_GHOST)
                .replace("@@NEXT@@", pn_card(PN_NEXT, next_p, titles[next_p["slug"]]) if next_p else PN_GHOST)
                .replace("@@CONTENT@@", content))
        (OUT / p["slug"] / "index.html").write_text(html, encoding="utf-8")
        kb = sum(f.stat().st_size for f in (OUT / p["slug"]).rglob("*") if f.is_file()) // 1024
        total_kb += kb
        print(f"  ✓ {p['slug']:<14} {title}  ({len(p['dims'])} 图, {kb}KB)")

    print(f"\n完成: {len(PROJECTS)} 页, 共 {total_kb // 1024}MB → fde/<slug>/")


if __name__ == "__main__":
    main()
