#!/usr/bin/env python3
"""Generate Live_Chat_Regression_Test_Report.pdf from regression JSON results."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
JSON_PATH = ROOT / "data" / "live_chat_regression_results.json"
OUT_PATH = ROOT / "Live_Chat_Regression_Test_Report.pdf"


def esc(text: str) -> str:
    return (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def main() -> None:
    data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "T",
        parent=styles["Title"],
        fontSize=18,
        spaceAfter=8,
        textColor=colors.HexColor("#0c1620"),
    )
    h1 = ParagraphStyle(
        "H1",
        parent=styles["Heading1"],
        fontSize=13,
        spaceBefore=14,
        spaceAfter=6,
        textColor=colors.HexColor("#1a2a3a"),
    )
    body = ParagraphStyle(
        "B", parent=styles["BodyText"], fontSize=9.5, leading=13, spaceAfter=4
    )
    small = ParagraphStyle(
        "S",
        parent=styles["BodyText"],
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor("#333333"),
    )
    cell = ParagraphStyle("C", parent=styles["BodyText"], fontSize=7.5, leading=9.5)
    ok = ParagraphStyle("OK", parent=body, textColor=colors.HexColor("#0a7a32"))
    bad = ParagraphStyle("BAD", parent=body, textColor=colors.HexColor("#aa1111"))

    story = []
    story.append(Paragraph("Live Chat Regression Test Report", title))
    story.append(
        Paragraph(
            "Tales of a Young Investor — website health after Live chat / Tawk.to changes",
            body,
        )
    )
    story.append(Spacer(1, 4))
    story.append(
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#d4af37"))
    )
    story.append(Spacer(1, 8))

    overall = (
        "PASS — all checks green"
        if data.get("ok")
        else "FAIL — see failures below"
    )
    story.append(Paragraph("1. Executive summary", h1))
    story.append(
        Paragraph(
            f"<b>Overall result: {overall}</b><br/>"
            f"Pass: <b>{data.get('pass')}</b> &nbsp; "
            f"Fail: <b>{data.get('fail')}</b> &nbsp; "
            f"Warn: <b>{data.get('warn')}</b> &nbsp; "
            f"Total: <b>{data.get('total')}</b><br/>"
            f"Base URL tested: {esc(str(data.get('base')))}<br/>"
            f"Started (UTC): {esc(str(data.get('started')))}<br/>"
            f"Finished (UTC): {esc(str(data.get('finished')))}<br/>"
            f"Elapsed: {data.get('elapsed_sec')} seconds<br/>"
            f"PDF generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            body,
        )
    )
    story.append(
        Paragraph(
            "This report documents an automated regression suite run after Live chat changes "
            "(simple Open live chat panel, hide Tawk “We are Here” bubble, lazy-load Tawk only "
            "when opening chat, anti-flash CSS). Goal: prove non-chat site features still work "
            "and chat isolation is correct.",
            body,
        )
    )

    by: dict[str, dict[str, int]] = {}
    for r in data["results"]:
        cat = r.get("category", "general")
        by.setdefault(cat, {"PASS": 0, "FAIL": 0, "WARN": 0})
        by[cat][r["status"]] = by[cat].get(r["status"], 0) + 1

    story.append(Paragraph("2. Results by category", h1))
    rows = [
        [
            Paragraph("<b>Category</b>", cell),
            Paragraph("<b>PASS</b>", cell),
            Paragraph("<b>FAIL</b>", cell),
            Paragraph("<b>WARN</b>", cell),
            Paragraph("<b>Total</b>", cell),
        ]
    ]
    for cat in sorted(by):
        p, f, w = by[cat]["PASS"], by[cat]["FAIL"], by[cat]["WARN"]
        rows.append(
            [
                Paragraph(esc(cat), cell),
                Paragraph(str(p), cell),
                Paragraph(str(f), cell),
                Paragraph(str(w), cell),
                Paragraph(str(p + f + w), cell),
            ]
        )
    t = Table(
        rows, colWidths=[1.6 * inch, 0.8 * inch, 0.8 * inch, 0.8 * inch, 0.8 * inch]
    )
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8d48b")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#f7f4ea")],
                ),
            ]
        )
    )
    story.append(t)

    story.append(Paragraph("3. What was verified", h1))
    bullets = [
        "All main HTML pages, robots.txt, sitemap, favicon load with HTTP 200",
        "Critical JS, weekly digest data, and hub images load",
        "Index DOM: Live chat controls, BTC/ETH/SPY prices, chart modal, donation copy",
        "Chat isolation: no composer leftovers; Tawk embed only loads on Open live chat click",
        "Anti-bubble CSS present; no auto Tawk load on page paint",
        "Internal links from main pages resolve on disk / HTTP",
        "All project JS files pass node --check syntax",
        "i18n JA/KO/ES globals correct; no paper-plane chat copy; English source OK",
        "CSP still allows Binance, Coinbase, Yahoo, Tawk, TradingView, fonts",
        "Live Binance and Coinbase APIs reachable",
    ]
    for b in bullets:
        story.append(Paragraph(f"• {esc(b)}", body))

    story.append(Paragraph("4. How to re-run", h1))
    story.append(
        Paragraph(
            "1) Start the site: <font face='Courier'>start-site.bat</font> "
            "(http://127.0.0.1:8080)<br/>"
            "2) Run: <font face='Courier'>python scripts/run_live_chat_regression.py</font><br/>"
            "3) JSON results: <font face='Courier'>data/live_chat_regression_results.json</font><br/>"
            "4) Rebuild this PDF: "
            "<font face='Courier'>python scripts/generate_live_chat_regression_pdf.py</font>",
            body,
        )
    )

    story.append(Paragraph("5. Detailed test cases", h1))
    story.append(
        Paragraph(
            "Full machine-readable detail is also in data/live_chat_regression_results.json.",
            small,
        )
    )

    drows = [
        [
            Paragraph("<b>Status</b>", cell),
            Paragraph("<b>Category</b>", cell),
            Paragraph("<b>Name</b>", cell),
            Paragraph("<b>Detail</b>", cell),
        ]
    ]
    for r in data["results"]:
        st = r["status"]
        if st == "PASS":
            color = "#0a7a32"
        elif st == "FAIL":
            color = "#aa1111"
        else:
            color = "#8a6d00"
        drows.append(
            [
                Paragraph(f'<font color="{color}"><b>{st}</b></font>', cell),
                Paragraph(esc(r.get("category", "")), cell),
                Paragraph(esc(r.get("name", "")), cell),
                Paragraph(esc((r.get("detail") or "")[:200]), cell),
            ]
        )

    chunk = 45
    for i in range(0, len(drows), chunk):
        part = drows[i : i + chunk]
        if i > 0:
            part = [drows[0]] + part
        dt = Table(
            part,
            colWidths=[0.55 * inch, 0.7 * inch, 2.4 * inch, 3.3 * inch],
            repeatRows=1,
        )
        dt.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe8f0")),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#bbbbbb")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]
            )
        )
        story.append(dt)
        story.append(Spacer(1, 8))

    story.append(Paragraph("6. Conclusion", h1))
    if data.get("ok"):
        story.append(
            Paragraph(
                "No regressions were found. Live chat changes (simple Open live chat flow, "
                "hidden “We are Here” bubble, lazy Tawk load) did not break pages, assets, "
                "prices, charts, links, i18n, CSP, or market API access. Safe to publish "
                "these local changes to GitHub when ready.",
                ok,
            )
        )
    else:
        story.append(
            Paragraph(
                "Failures were detected; fix them before pushing to GitHub.", bad
            )
        )

    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            "Source files: scripts/run_live_chat_regression.py · "
            "data/live_chat_regression_results.json · scripts/HOW-TO-LIVE-CHAT.txt · "
            "scripts/generate_live_chat_regression_pdf.py",
            small,
        )
    )

    doc = SimpleDocTemplate(
        str(OUT_PATH),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title="Live Chat Regression Test Report",
        author="Tales of a Young Investor",
    )
    doc.build(story)
    print(f"WROTE {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
