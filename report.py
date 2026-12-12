"""Writes the agent's results back into one workbook (Google-Sheets-importable).

The Summary and Daily tabs use live formulas over 'Campaign Data' and the labelled 'CRM Leads' tab,
so numbers recalculate in Google Sheets / Excel."""
from __future__ import annotations

from datetime import datetime

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(bold=True, color="FFFFFF")
BOLD = Font(bold=True)
FILLS = {"Valid": "E2EFDA", "Junk": "F8CBAD", "Duplicate": "FFF2CC"}
INR = '"₹"#,##0'


def _header(ws, row=1):
    for c in ws[row]:
        c.fill, c.font = HDR_FILL, HDR_FONT
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.freeze_panes = ws.cell(row=row + 1, column=1)


def _widths(ws, widths: dict[str, int]):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def _df(ws, df: pd.DataFrame):
    ws.append(list(df.columns))
    for row in df.itertuples(index=False):
        ws.append([None if (isinstance(v, float) and pd.isna(v)) else (v.to_pydatetime() if isinstance(v, pd.Timestamp) else v) for v in row])
    _header(ws)


def build(path, camp, leads, m, bids, alerts, acc, msg, notes, ai, run_log, days, new_alerts):
    wb = Workbook()
    camps = list(m["campaign"])

    # ---------------- Campaign Data (raw)
    ws_c = wb.active
    ws_c.title = "Campaign Data"
    _df(ws_c, camp)
    for r in range(2, ws_c.max_row + 1):
        ws_c.cell(r, 1).number_format = "dd-mmm-yyyy"
    _widths(ws_c, {"A": 12, "B": 11, "C": 30, "D": 22})
    nC = ws_c.max_row

    # ---------------- CRM Leads (+ Label, Interest written by agent)
    ws_l = wb.create_sheet("CRM Leads")
    _df(ws_l, leads)
    for r in range(2, ws_l.max_row + 1):
        ws_l.cell(r, 2).number_format = "dd-mmm-yyyy"
        lab = ws_l.cell(r, 11).value
        if lab in FILLS:
            ws_l.cell(r, 11).fill = PatternFill("solid", fgColor=FILLS[lab])
    _widths(ws_l, {"A": 8, "B": 12, "D": 28, "E": 20, "F": 16, "G": 28, "I": 14, "J": 42, "K": 10, "L": 9, "M": 45, "N": 16})
    nL = ws_l.max_row
    CD = "'Campaign Data'!"
    CL = "'CRM Leads'!"
    rngC = lambda col: f"{CD}${col}$2:${col}${nC}"
    rngL = lambda col: f"{CL}${col}$2:${col}${nL}"

    # ---------------- Summary (formulas)
    ws = wb.create_sheet("Summary", 0)
    ws["A1"] = "Nova Institute of Management – Campaign Performance, 16–29 Nov 2026"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Goal: ≥25 valid leads/day at ≤₹800 per valid lead. All figures below are formulas over 'Campaign Data' and the agent-labelled 'CRM Leads' tab."
    heads = ["Campaign", "Daily Budget (₹)", "Spend (₹)", "Impressions", "Clicks", "CTR", "CPC (₹)", "Platform Leads",
             "CRM Leads", "Valid Leads", "Junk", "Duplicate", "Valid %", "Hot Leads", "Cost / Valid Lead (₹)",
             "Valid Leads / Day", "Meets ₹800 goal?"]
    ws.append([])
    ws.append(heads)
    start = 5
    for i, c in enumerate(camps):
        r = start + i
        ws.append([c,
                   f'=INDEX({rngC("G")},MATCH(A{r},{rngC("C")},0))',
                   f'=SUMIFS({rngC("J")},{rngC("C")},A{r})',
                   f'=SUMIFS({rngC("H")},{rngC("C")},A{r})',
                   f'=SUMIFS({rngC("I")},{rngC("C")},A{r})',
                   f'=IFERROR(E{r}/D{r},0)',
                   f'=IFERROR(C{r}/E{r},0)',
                   f'=SUMIFS({rngC("K")},{rngC("C")},A{r})',
                   f'=COUNTIFS({rngL("D")},A{r})',
                   f'=COUNTIFS({rngL("D")},A{r},{rngL("K")},"Valid")',
                   f'=COUNTIFS({rngL("D")},A{r},{rngL("K")},"Junk")',
                   f'=COUNTIFS({rngL("D")},A{r},{rngL("K")},"Duplicate")',
                   f'=IFERROR(J{r}/I{r},0)',
                   f'=COUNTIFS({rngL("D")},A{r},{rngL("L")},"Hot")',
                   f'=IFERROR(C{r}/J{r},0)',
                   f'=J{r}/{days}',
                   f'=IF(O{r}<=800,"Yes","No")'])
    t = start + len(camps)
    end = t - 1
    ws.append(["TOTAL", f"=SUM(B{start}:B{end})", f"=SUM(C{start}:C{end})", f"=SUM(D{start}:D{end})",
               f"=SUM(E{start}:E{end})", f"=IFERROR(E{t}/D{t},0)", f"=IFERROR(C{t}/E{t},0)", f"=SUM(H{start}:H{end})",
               f"=SUM(I{start}:I{end})", f"=SUM(J{start}:J{end})", f"=SUM(K{start}:K{end})", f"=SUM(L{start}:L{end})",
               f"=IFERROR(J{t}/I{t},0)", f"=SUM(N{start}:N{end})", f"=IFERROR(C{t}/J{t},0)", f"=J{t}/{days}",
               f'=IF(AND(O{t}<=800,P{t}>=25),"Yes","No")'])
    for c in ws[t]:
        c.font = BOLD
    _header(ws, 4)
    for r in range(start, t + 1):
        for col in "BCGO":
            ws[f"{col}{r}"].number_format = INR
        for col in "FM":
            ws[f"{col}{r}"].number_format = "0.0%"
        ws[f"P{r}"].number_format = "0.0"
    k = t + 2
    ws[f"A{k}"] = "Goal check"; ws[f"A{k}"].font = BOLD
    ws[f"A{k+1}"] = "Valid leads per day (goal ≥25)"; ws[f"B{k+1}"] = f"=P{t}"; ws[f"C{k+1}"] = f'=IF(B{k+1}>=25,"On track","Below goal")'
    ws[f"A{k+2}"] = "Cost per valid lead (goal ≤₹800)"; ws[f"B{k+2}"] = f"=O{t}"; ws[f"C{k+2}"] = f'=IF(B{k+2}<=800,"On track","Above goal")'
    ws[f"A{k+3}"] = "Valid leads – week 1 (16–22 Nov)"; ws[f"B{k+3}"] = f'=COUNTIFS({rngL("K")},"Valid",{rngL("B")},"<="&DATE(2026,11,22))'
    ws[f"A{k+4}"] = "Valid leads – week 2 (23–29 Nov)"; ws[f"B{k+4}"] = f'=COUNTIFS({rngL("K")},"Valid",{rngL("B")},">="&DATE(2026,11,23))'
    ws[f"B{k+1}"].number_format = "0.0"; ws[f"B{k+2}"].number_format = INR
    ws[f"A{k+6}"] = "Lead labels"; ws[f"A{k+6}"].font = BOLD
    for j, lab in enumerate(["Valid", "Junk", "Duplicate", "Hot", "Warm", "Cold"]):
        col = "K" if j < 3 else "L"
        ws[f"A{k+7+j}"] = lab
        ws[f"B{k+7+j}"] = f'=COUNTIFS({rngL(col)},"{lab}")'
    _widths(ws, {"A": 34, **{get_column_letter(i): 13 for i in range(2, 18)}})

    # ---------------- Daily (formulas) + chart
    wd = wb.create_sheet("Daily", 1)
    wd.append(["Date", "Spend (₹)", "Valid Leads", "Cost / Valid Lead (₹)", "Goal: Valid Leads/Day", "Platform Leads", "CRM Leads"])
    for i, d in enumerate(sorted(camp["Date"].unique())):
        r = i + 2
        wd.append([pd.Timestamp(d).to_pydatetime(),
                   f'=SUMIFS({rngC("J")},{rngC("A")},A{r})',
                   f'=COUNTIFS({rngL("B")},A{r},{rngL("K")},"Valid")',
                   f'=IFERROR(B{r}/C{r},0)', 25,
                   f'=SUMIFS({rngC("K")},{rngC("A")},A{r})',
                   f'=COUNTIFS({rngL("B")},A{r})'])
        wd[f"A{r}"].number_format = "dd-mmm"
        wd[f"B{r}"].number_format = INR; wd[f"D{r}"].number_format = INR
    n = wd.max_row
    _header(wd)
    _widths(wd, {"A": 12, "B": 12, "C": 12, "D": 18, "E": 18, "F": 14, "G": 12})
    bar = BarChart()
    bar.title = "Daily Spend vs Valid Leads"
    bar.y_axis.title = "Spend (₹)"
    bar.add_data(Reference(wd, min_col=2, min_row=1, max_row=n), titles_from_data=True)
    bar.set_categories(Reference(wd, min_col=1, min_row=2, max_row=n))
    line = LineChart()
    line.add_data(Reference(wd, min_col=3, min_row=1, max_row=n), titles_from_data=True)
    line.add_data(Reference(wd, min_col=5, min_row=1, max_row=n), titles_from_data=True)
    line.y_axis.axId = 200
    line.y_axis.title = "Valid leads"
    line.y_axis.crosses = "max"
    bar += line
    bar.height, bar.width = 9, 20
    wd.add_chart(bar, "I2")

    # ---------------- Bid Suggestions
    wbids = wb.create_sheet("Bid Suggestions", 2)
    _df(wbids, pd.DataFrame(bids))
    _widths(wbids, {"A": 30, "B": 32, "C": 12, "D": 50, "E": 18, "F": 9, "G": 9, "H": 10, "I": 34, "J": 70, "K": 16})
    for row in wbids.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    # ---------------- Change Log (every suggestion, before being applied)
    wcl = wb.create_sheet("Change Log", 3)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = []
    for i, b in enumerate(bids, 1):
        appr = b.get("Approval", "")
        status = ("Auto-approved – ready to apply" if appr.startswith("Auto") else
                  "Logged – no action" if appr == "No change" else
                  "Recommendation – send to creative team" if appr.startswith("Recommendation") else
                  "PENDING human approval")
        rows.append({"Change ID": f"CHG-{datetime.now():%Y%m%d}-{i:02d}", "Logged At": now, "Campaign": b.get("Campaign"),
                     "Proposed Change": b.get("Action"), "Type": b.get("Change Type"), "From": b.get("From"), "To": b.get("To"),
                     "Change %": b.get("Change %"), "Rule Applied": appr, "Status": status,
                     "Approved By": "", "Approved At": "", "Applied?": "No", "Notes": b.get("Reason (data)")})
    _df(wcl, pd.DataFrame(rows))
    _widths(wcl, {"A": 18, "B": 16, "C": 30, "D": 48, "E": 16, "I": 34, "J": 30, "K": 14, "L": 14, "M": 9, "N": 60})

    # ---------------- Alerts
    wa = wb.create_sheet("Alerts", 4)
    _df(wa, alerts)
    _widths(wa, {"A": 12, "B": 30, "C": 30, "D": 80, "E": 20})

    # ---------------- WhatsApp
    ww = wb.create_sheet("WhatsApp Update", 5)
    ww["A1"] = "Client update (WhatsApp, ≤6 lines)"; ww["A1"].font = BOLD
    for i, line in enumerate(msg.splitlines(), 2):
        ww[f"A{i}"] = line
    ww[f"A{len(msg.splitlines()) + 3}"] = f"Line count: {len(msg.splitlines())} (limit 6)"
    ww.column_dimensions["A"].width = 130

    # ---------------- Accuracy Check
    wacc = wb.create_sheet("Accuracy Check")
    agree = acc["Agree"].mean()
    wacc["A1"] = "Self-check: AI labels vs deterministic rule engine"; wacc["A1"].font = BOLD
    wacc["A2"] = "Leads checked"; wacc["B2"] = len(acc)
    wacc["A3"] = "Agreement (Label + Interest)"; wacc["B3"] = agree; wacc["B3"].number_format = "0.0%"
    wacc["A4"] = "Label agreement"; wacc["B4"] = (acc["Label"] == acc["Rule Label"]).mean(); wacc["B4"].number_format = "0.0%"
    wacc["A5"] = "Disagreements (review these first)"; wacc["B5"] = int((~acc["Agree"]).sum())
    wacc["A6"] = "How it improves: disagreements are reviewed by a human; confirmed corrections become new keywords/examples in the prompt (prompts.py) for the next run."
    dis = acc[~acc["Agree"]]
    wacc.append([])
    hdr_row = 8
    wacc.append(list(acc.columns))
    for row in (dis if len(dis) else acc.head(0)).itertuples(index=False):
        wacc.append(list(row))
    for c in wacc[hdr_row]:
        c.fill, c.font = HDR_FILL, HDR_FONT
    _widths(wacc, {"A": 34, "B": 20, "C": 16, "D": 42, "E": 10, "F": 9, "G": 11, "H": 12, "I": 8})

    # ---------------- Agent Insights + Run Log + Prompts
    wi = wb.create_sheet("Agent Notes")
    wi["A1"] = "Anomalies detected by code (sent to the AI as context)"; wi["A1"].font = BOLD
    for i, nt in enumerate(notes, 2):
        wi[f"A{i}"] = "• " + nt
    r0 = len(notes) + 3
    wi[f"A{r0}"] = f"Run log – mode: {'Gemini ' + ai.model if ai.enabled else 'rule-based fallback'}; Gemini calls: {ai.calls}; new alerts this run: {new_alerts}"
    wi[f"A{r0}"].font = BOLD
    for i, l in enumerate(run_log, r0 + 1):
        wi[f"A{i}"] = l
    wi.column_dimensions["A"].width = 160

    wp = wb.create_sheet("AI Prompts")
    import prompts as P
    wp.append(["Prompt", "Text (saved in prompts.py)"])
    for name in ["LEAD_NAMES_PROMPT", "LEAD_ENQUIRY_PROMPT", "BID_PROMPT", "WHATSAPP_PROMPT"]:
        wp.append([name, getattr(P, name)])
    _header(wp)
    wp.column_dimensions["A"].width = 24
    wp.column_dimensions["B"].width = 140
    for row in wp.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    wb.save(path)
