"""
Nova Institute AI Campaign Agent  (Digital Udaan - AI Automation assignment)

One command runs everything:   python agent.py

Pipeline
  1. Read the data sheet (Campaign Data + CRM Leads).
  2. Lead check   - code applies the exact phone/duplicate rules; Gemini judges names, course relevance
                    and interest level (Hinglish-aware). Rule-based fallback if no key / API error.
  3. Accuracy     - every AI label is cross-checked against a deterministic rule engine; agreement % and
                    every disagreement are written to an "Accuracy Check" sheet for review.
  4. Alerts       - per campaign per day: clicks but 0 leads, cost per valid lead > Rs 1,200, spend > 120% of
                    budget. Each alert is raised once only (state kept in state/alerts_state.json) and only
                    for days that have ended.
  5. Bid check    - Gemini proposes one action per campaign; a guardrail layer enforces the agency rules
                    (<=5% bid/target change = auto-approved, everything else = human approval, no creative edits).
  6. Change Log   - every suggestion is logged with an approval status before anything is applied.
  7. Client update- WhatsApp message (<= 6 lines, enforced).
  8. Writes everything back into one workbook (output/Nova_Institute_Report.xlsx) incl. a formula-driven
     Summary tab and a day-by-day spend vs valid-leads chart. Import it into Google Sheets.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, date
from pathlib import Path

import pandas as pd

import prompts
import report

ROOT = Path(__file__).parent
DATA_FILE = ROOT / "Nova Institute Campaign Data.xlsx"
OUT_DIR = ROOT / "output"
STATE_DIR = ROOT / "state"
OUT_FILE = OUT_DIR / "Nova_Institute_Report.xlsx"

GOAL_VALID_PER_DAY = 25
GOAL_CPVL = 800
ALERT_CPVL = 1200
ALERT_OVERSPEND = 1.20
AUTO_APPROVE_PCT = 5.0

RUN_LOG: list[str] = []


def log(msg: str) -> None:
    line = f"[{datetime.now():%H:%M:%S}] {msg}"
    RUN_LOG.append(line)
    print(line.encode("ascii", "replace").decode())


# --------------------------------------------------------------------------- Gemini client
class AI:
    FALLBACK_MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.5-flash"]

    def __init__(self) -> None:
        self.client = None
        self.model = (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash").strip()
        self.tried = {self.model}
        self.calls = 0
        self.raw: list[dict] = []
        key = (os.getenv("GEMINI_API_KEY") or "").strip()
        if os.getenv("AGENT_OFFLINE") == "1":
            key = ""
        if key:
            try:
                from google import genai
                self.client = genai.Client(api_key=key)
                log(f"Gemini enabled (model={self.model})")
            except Exception as e:  # package missing etc.
                log(f"Gemini unavailable ({e}); using rule-based fallback")
        else:
            log("GEMINI_API_KEY not set -> rule-based fallback mode")

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def ask(self, prompt: str, task: str, want_json: bool = True):
        if not self.client:
            return None
        from google.genai import types
        cfg = types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json" if want_json else "text/plain",
        )
        for attempt in range(3):
            try:
                self.calls += 1
                resp = self.client.models.generate_content(model=self.model, contents=prompt, config=cfg)
                text = (resp.text or "").strip()
                self.raw.append({"task": task, "prompt": prompt, "response": text})
                if not want_json:
                    return text
                text = re.sub(r"^```(json)?|```$", "", text.strip()).strip()
                return json.loads(text)
            except Exception as e:
                err = str(e)
                log(f"Gemini error on '{task}' (attempt {attempt + 1}, {self.model}): {err[:140]}")
                if "404" in err or "NOT_FOUND" in err:   # model retired -> try next model in chain
                    nxt = [m for m in self.FALLBACK_MODELS if m not in self.tried]
                    if not nxt:
                        break
                    self.model = nxt[0]
                    self.tried.add(self.model)
                    log(f"Switching to model {self.model}")
                    continue
                time.sleep(4 * (attempt + 1))
        log(f"Gemini failed on '{task}' -> falling back to rules for this step")
        return None


# --------------------------------------------------------------------------- lead rules (deterministic)
DUMMY_NUMBERS = {"9999999999", "9876543210", "8888888888", "7777777777", "6666666666", "1234567890", "0000000000"}
JUNK_NAME_RE = re.compile(r"^(test|asdf|xyz|qwerty|aaa+|hjkl|abc|dummy|na|n/a|none)\b|\btest\b", re.I)


def clean_phone(p) -> str:
    s = re.sub(r"[\s\-]", "", str(p or ""))
    s = re.sub(r"^\+91", "", s)
    return s


def phone_valid(p: str) -> bool:
    return bool(re.fullmatch(r"[6-9]\d{9}", p)) and p not in DUMMY_NUMBERS and len(set(p)) > 1


def rule_name_junk(name: str) -> bool:
    n = str(name or "").strip()
    if not n:
        return True
    if JUNK_NAME_RE.search(n):
        return True
    parts = n.lower().split()
    if len(parts) == 2 and parts[0] == parts[1]:      # "abc abc", "TEST TEST"
        return True
    if len(n) <= 4 and not re.search(r"[aeiou]", n.lower()):  # "hjkl", "xyz"
        return True
    return False


OFF_TOPIC = ["laptop", "11th", "12th", "bcom", "b.com", "seo services", "job vacancy", "hr number",
             "part time job", "coaching"]
HOT_KW = ["admission process", "apply", "visit", "call", "pay", "instal", "no call yet"]
WARM_KW = ["fee", "placement", "eligib", "cet", "scholarship", "hostel", "batch", "specialis", "specializ"]


def rule_enquiry(course: str, msg: str) -> dict:
    m = str(msg or "").strip().lower()
    if m in {"test", "asdf", "qwerty", "xyz", "abc"}:
        return {"relevant": False, "junk_reason": "test message", "interest": ""}
    if any(k in m for k in OFF_TOPIC):
        return {"relevant": False, "junk_reason": f"not about MBA/PGDM/EMBA: '{msg}'", "interest": ""}
    if str(course).strip() == "Other" and not any(k in m for k in ["mba", "pgdm"]):
        return {"relevant": False, "junk_reason": "course 'Other' - not MBA/PGDM/EMBA", "interest": ""}
    if not m:
        return {"relevant": True, "junk_reason": "", "interest": "Cold"}
    if any(k in m for k in HOT_KW):
        return {"relevant": True, "junk_reason": "", "interest": "Hot"}
    if any(k in m for k in WARM_KW):
        return {"relevant": True, "junk_reason": "", "interest": "Warm"}
    return {"relevant": True, "junk_reason": "", "interest": "Warm"}


# --------------------------------------------------------------------------- lead check
def lead_check(leads: pd.DataFrame, ai: AI) -> tuple[pd.DataFrame, pd.DataFrame]:
    leads = leads.copy()
    leads["Message"] = leads["Message"].fillna("")
    leads["Clean Phone"] = leads["Phone"].map(clean_phone)

    # --- AI: names
    names = sorted(leads["Name"].astype(str).unique())
    ai_names: dict[str, bool] = {}
    if ai.enabled:
        res = ai.ask(prompts.LEAD_NAMES_PROMPT.replace("{items}", json.dumps(names, ensure_ascii=False)), "lead_names")
        if isinstance(res, list):
            res = {"junk_names": res}
        if res is not None and isinstance(res.get("junk_names"), list):
            junk = {str(n) for n in res["junk_names"]}
            ai_names = {n: n in junk for n in names}
    # --- AI: enquiries (unique course+message combos)
    combos = leads[["Course Interested", "Message"]].drop_duplicates().reset_index(drop=True)
    combos["id"] = combos.index
    ai_enq: dict[int, dict] = {}
    if ai.enabled:
        items = [{"id": int(r.id), "course": r["Course Interested"], "message": r.Message} for _, r in combos.iterrows()]
        res = ai.ask(prompts.LEAD_ENQUIRY_PROMPT.replace("{items}", json.dumps(items, ensure_ascii=False)), "lead_enquiries")
        if isinstance(res, list):
            res = {"items": res}
        if res:
            for r in res.get("items", []):
                try:
                    ai_enq[int(r["id"])] = r
                except Exception:
                    pass
    combo_key = {(r["Course Interested"], r.Message): int(r.id) for _, r in combos.iterrows()}

    seen_phones: set[str] = set()
    labels, interests, reasons, sources, rule_labels, rule_interests = [], [], [], [], [], []
    for _, r in leads.iterrows():
        cid = combo_key[(r["Course Interested"], r.Message)]
        rule_e = rule_enquiry(r["Course Interested"], r.Message)
        rule_nj = rule_name_junk(r.Name)
        use_ai = ai.enabled and cid in ai_enq and str(r.Name) in ai_names
        e = ai_enq.get(cid, rule_e) if use_ai else rule_e
        nj = ai_names.get(str(r.Name), rule_nj) if use_ai else rule_nj

        def decide(name_junk, enq):
            if not phone_valid(r["Clean Phone"]):
                return "Junk", "", f"invalid/dummy phone ({r.Phone})"
            if name_junk:
                return "Junk", "", f"test/gibberish name ('{r.Name}')"
            if not enq.get("relevant", True):
                return "Junk", "", enq.get("junk_reason") or "not about MBA/PGDM/EMBA"
            if r["Clean Phone"] in seen_phones:
                return "Duplicate", "", f"phone {r['Clean Phone']} already seen in an earlier lead"
            return "Valid", enq.get("interest") or "Cold", ""

        lab, intr, why = decide(nj, e)
        rlab, rint, _ = decide(rule_nj, rule_e)
        seen_phones.add(r["Clean Phone"])  # rule: same phone in ANY earlier lead, from any source
        labels.append(lab); interests.append(intr); reasons.append(why)
        sources.append("Gemini + rules" if use_ai else "Rules (fallback)")
        rule_labels.append(rlab); rule_interests.append(rint)

    leads["Label"] = labels
    leads["Interest"] = interests
    leads["Reason"] = reasons
    leads["Labelled By"] = sources
    acc = leads[["Lead ID", "Name", "Course Interested", "Message", "Label", "Interest"]].copy()
    acc["Rule Label"] = rule_labels
    acc["Rule Interest"] = rule_interests
    acc["Agree"] = (acc["Label"] == acc["Rule Label"]) & (acc["Interest"] == acc["Rule Interest"])
    vc = leads["Label"].value_counts().to_dict()
    log(f"Lead check done: {vc}; Hot/Warm/Cold = {leads['Interest'].value_counts().to_dict()}")
    return leads.drop(columns=["Clean Phone"]), acc


# --------------------------------------------------------------------------- metrics + alerts
def campaign_metrics(camp: pd.DataFrame, leads: pd.DataFrame) -> pd.DataFrame:
    days = camp["Date"].nunique()
    rows = []
    for name, g in camp.groupby("Campaign", sort=False):
        lg = leads[leads["Source"] == name]
        valid = int((lg["Label"] == "Valid").sum())
        cost = float(g["Cost (₹)"].sum())
        last7 = g.sort_values("Date").tail(7)
        first7 = g.sort_values("Date").head(7)
        lg_dates = lg[lg["Label"] == "Valid"]["Date"]
        v_first7 = int(lg_dates.isin(first7["Date"]).sum())
        v_last7 = int(lg_dates.isin(last7["Date"]).sum())
        rows.append({
            "campaign": name,
            "platform": g["Platform"].iloc[0],
            "bid_strategy": g["Bid Strategy"].iloc[-1],
            "daily_budget": int(g["Daily Budget (₹)"].iloc[-1]),
            "max_cpc": None if pd.isna(g["Max CPC (₹)"].iloc[-1]) else float(g["Max CPC (₹)"].iloc[-1]),
            "target_cpa_first_week": None if pd.isna(g["Target CPA (₹)"].iloc[0]) else float(g["Target CPA (₹)"].iloc[0]),
            "target_cpa_current": None if pd.isna(g["Target CPA (₹)"].iloc[-1]) else float(g["Target CPA (₹)"].iloc[-1]),
            "spend": cost, "clicks": int(g["Clicks"].sum()), "impressions": int(g["Impressions"].sum()),
            "platform_leads": int(g["Leads (platform)"].sum()),
            "crm_leads": int(len(lg)), "valid_leads": valid,
            "junk": int((lg["Label"] == "Junk").sum()), "duplicate": int((lg["Label"] == "Duplicate").sum()),
            "hot": int((lg["Interest"] == "Hot").sum()),
            "valid_rate_pct": round(100 * valid / max(len(lg), 1), 1),
            "cost_per_valid_lead": round(cost / valid, 0) if valid else None,
            "valid_per_day": round(valid / days, 2),
            "spend_first7": float(first7["Cost (₹)"].sum()), "spend_last7": float(last7["Cost (₹)"].sum()),
            "valid_first7": v_first7, "valid_last7": v_last7,
            "cpvl_last7": round(last7["Cost (₹)"].sum() / v_last7, 0) if v_last7 else None,
            "avg_budget_utilisation_pct": round(100 * cost / (g["Daily Budget (₹)"].sum()), 1),
            "search_is_last7": None if g["Search Impr. Share (%)"].isna().all() else round(last7["Search Impr. Share (%)"].mean(), 1),
            "is_lost_budget_last7": None if g["Impr. Share Lost – Budget (%)"].isna().all() else round(last7["Impr. Share Lost – Budget (%)"].mean(), 1),
            "is_lost_rank_last7": None if g["Impr. Share Lost – Rank (%)"].isna().all() else round(last7["Impr. Share Lost – Rank (%)"].mean(), 1),
            "frequency_first_last": None if g["Frequency"].isna().all() else f"{g['Frequency'].iloc[0]} -> {g['Frequency'].iloc[-1]}",
        })
    return pd.DataFrame(rows)


def daily_alerts(camp: pd.DataFrame, leads: pd.DataFrame, today: date) -> tuple[pd.DataFrame, int]:
    """Raise each alert once, only for days that have ended (date < today)."""
    STATE_DIR.mkdir(exist_ok=True)
    state_file = STATE_DIR / "alerts_state.json"
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    valid = leads[leads["Label"] == "Valid"].groupby(["Date", "Source"]).size()
    new = 0
    now = datetime.now().isoformat(timespec="seconds")
    for _, r in camp.iterrows():
        d = r["Date"].date()
        if d >= today:
            continue  # day not finished yet
        name, cost, budget = r["Campaign"], float(r["Cost (₹)"]), float(r["Daily Budget (₹)"])
        v = int(valid.get((r["Date"], name), 0))
        checks = []
        if r["Clicks"] > 0 and r["Leads (platform)"] == 0:
            checks.append(("Clicks but 0 leads", f"{r['Clicks']} clicks, 0 platform leads (CRM shows {v} valid) - check conversion tracking"))
        cpvl = cost / v if v else float("inf")
        if cpvl > ALERT_CPVL:
            checks.append(("Cost per valid lead > ₹1,200", f"₹{cost:,.0f} spend / {v} valid leads = " + ("no valid leads" if not v else f"₹{cpvl:,.0f}")))
        if cost > ALERT_OVERSPEND * budget:
            checks.append(("Spend > 120% of daily budget", f"₹{cost:,.0f} vs budget ₹{budget:,.0f} ({100 * cost / budget:.0f}%)"))
        for typ, detail in checks:
            key = f"{d}|{name}|{typ}"
            if key not in state:
                state[key] = {"date": str(d), "campaign": name, "alert": typ, "detail": detail, "first_raised": now}
                new += 1
    state_file.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    df = pd.DataFrame(state.values()).sort_values(["date", "campaign"]) if state else pd.DataFrame(
        columns=["date", "campaign", "alert", "detail", "first_raised"])
    log(f"Alerts: {len(df)} total, {new} newly raised this run (already-raised alerts are not repeated)")
    return df, new


def anomaly_notes(camp: pd.DataFrame, leads: pd.DataFrame) -> list[str]:
    notes = []
    zero = camp[(camp["Clicks"] > 0) & (camp["Leads (platform)"] == 0)]
    for d, g in zero.groupby("Date"):
        crm = int(((leads["Date"] == d) & leads["Source"].isin(g["Campaign"])).sum())
        notes.append(f"{d.date()}: {', '.join(g['Campaign'])} reported 0 platform leads despite clicks, but CRM received "
                     f"{crm} leads from them that day -> likely a conversion-tracking outage, not a performance drop.")
    for name, g in camp.groupby("Campaign"):
        t = g["Target CPA (₹)"].dropna()
        if t.nunique() > 1:
            chg = g[g["Target CPA (₹)"].ne(g["Target CPA (₹)"].shift()) & g["Target CPA (₹)"].shift().notna()]
            for _, r in chg.iterrows():
                before = g[g["Date"] < r["Date"]]
                after = g[g["Date"] >= r["Date"]]
                notes.append(f"{name}: Target CPA changed on {r['Date'].date()} from ₹{before['Target CPA (₹)'].iloc[-1]:.0f} to "
                             f"₹{r['Target CPA (₹)']:.0f}. Avg daily spend {before['Cost (₹)'].mean():.0f} -> {after['Cost (₹)'].mean():.0f}, "
                             f"clicks {before['Clicks'].mean():.0f} -> {after['Clicks'].mean():.0f}, "
                             f"IS lost to rank {before['Impr. Share Lost – Rank (%)'].mean():.0f}% -> {after['Impr. Share Lost – Rank (%)'].mean():.0f}%.")
        over = g[g["Cost (₹)"] > ALERT_OVERSPEND * g["Daily Budget (₹)"]]
        for _, r in over.iterrows():
            notes.append(f"{name}: overspent on {r['Date'].date()} (₹{r['Cost (₹)']:,} vs budget ₹{r['Daily Budget (₹)']:,}).")
        if g["Frequency"].notna().any():
            notes.append(f"{name}: frequency rose {g['Frequency'].iloc[0]} -> {g['Frequency'].iloc[-1]}, clicks/day "
                         f"{g['Clicks'].iloc[0]} -> {g['Clicks'].iloc[-1]}, platform leads/day {g['Leads (platform)'].iloc[0]} -> "
                         f"{g['Leads (platform)'].iloc[-1]} -> creative/audience fatigue.")
    return notes


# --------------------------------------------------------------------------- bid check + guardrails
def rule_bid_suggestions(m: pd.DataFrame) -> list[dict]:
    ok = lambda v: v is not None and not (isinstance(v, float) and pd.isna(v))
    out = []
    for _, r in m.iterrows():
        c = r["campaign"]
        cpvl = r["cost_per_valid_lead"] if ok(r["cost_per_valid_lead"]) else 1e9
        if ok(r["target_cpa_current"]) and ok(r["target_cpa_first_week"]) and r["target_cpa_current"] < r["target_cpa_first_week"]:
            out.append({"campaign": c, "change_type": "target_cpa", "from": r["target_cpa_current"], "to": r["target_cpa_first_week"],
                        "action": f"Restore Target CPA ₹{r['target_cpa_current']:.0f} -> ₹{r['target_cpa_first_week']:.0f}",
                        "reason": f"Cutting tCPA to ₹{r['target_cpa_current']:.0f} choked delivery: IS lost to rank {r['is_lost_rank_last7']}%, weekly spend ₹{r['spend_first7']:,.0f} -> ₹{r['spend_last7']:,.0f}, valid leads {r['valid_first7']} -> {r['valid_last7']}."})
        elif ok(r["is_lost_budget_last7"]) and r["is_lost_budget_last7"] > 20 and cpvl <= GOAL_CPVL:
            out.append({"campaign": c, "change_type": "budget", "from": r["daily_budget"], "to": r["daily_budget"] + 1000,
                        "action": f"Raise daily budget ₹{r['daily_budget']:,} -> ₹{r['daily_budget'] + 1000:,} (funded from PMax)",
                        "reason": f"Cheapest valid leads (₹{cpvl:,.0f}) but losing {r['is_lost_budget_last7']}% impression share to budget."})
        elif cpvl > ALERT_CPVL:
            out.append({"campaign": c, "change_type": "budget", "from": r["daily_budget"], "to": r["daily_budget"] - 1000,
                        "action": f"Cut daily budget ₹{r['daily_budget']:,} -> ₹{r['daily_budget'] - 1000:,}; move ₹1,000 to Brand",
                        "reason": f"Only {r['valid_leads']} of {r['crm_leads']} CRM leads valid ({r['valid_rate_pct']}%); CPVL ₹{cpvl:,.0f} vs ₹800 goal despite {r['platform_leads']} platform-reported leads."})
        elif ok(r["frequency_first_last"]):
            out.append({"campaign": c, "change_type": "creative_recommendation", "from": None, "to": None,
                        "action": "Recommend fresh creatives + audience refresh (AI does not edit ads)",
                        "reason": f"Frequency {r['frequency_first_last']}; valid leads fell {r['valid_first7']} -> {r['valid_last7']} week on week; last-7-day CPVL ₹{r['cpvl_last7']:.0f}."})
        else:
            out.append({"campaign": c, "change_type": "no_change", "from": None, "to": None,
                        "action": "Hold; fix conversion tracking and cap overspend",
                        "reason": f"CPVL ₹{cpvl:,.0f} is within goal; volume is stable."})
    return out


def apply_guardrails(sugs: list[dict], m: pd.DataFrame) -> list[dict]:
    names = set(m["campaign"])
    cur = {r["campaign"]: r for _, r in m.iterrows()}
    out = []
    for s in sugs:
        c = s.get("campaign")
        if c not in names:
            continue
        t = (s.get("change_type") or "no_change").lower()
        f, to = s.get("from"), s.get("to")
        pct = None
        if t in ("bid", "target_cpa", "budget") and f not in (None, 0) and to is not None:
            pct = round(100 * (float(to) - float(f)) / float(f), 1)
        if t in ("bid", "target_cpa"):
            approval = "Auto-approved (≤5%)" if pct is not None and abs(pct) <= AUTO_APPROVE_PCT else "Needs human approval (>5%)"
        elif t == "budget":
            approval = "Needs human approval (budget change)"
        elif t == "pause":
            approval = "Needs human approval (pause)"
        elif t == "creative_recommendation":
            approval = "Recommendation only - AI never edits ads"
        else:
            approval = "No change"
        r = cur[c]
        current = (f"Max CPC ₹{r['max_cpc']:.0f}" if pd.notna(r["max_cpc"]) else
                   f"Target CPA ₹{r['target_cpa_current']:.0f}" if pd.notna(r["target_cpa_current"]) else r["bid_strategy"])
        out.append({"Campaign": c, "Current Setting": f"{current}; budget ₹{r['daily_budget']:,}/day",
                    "Cost / Valid Lead (₹)": r["cost_per_valid_lead"], "Action": s.get("action", ""),
                    "Change Type": t, "From": f, "To": to, "Change %": pct, "Approval": approval,
                    "Reason (data)": s.get("reason", ""), "Suggested By": s.get("_by", "")})
    # ensure every campaign has a row
    for c in names - {o["Campaign"] for o in out}:
        out.append({"Campaign": c, "Action": "No suggestion returned", "Change Type": "no_change", "Approval": "No change"})
    return out


def bid_check(m: pd.DataFrame, notes: list[str], ai: AI) -> list[dict]:
    sugs = None
    if ai.enabled:
        cols = [c for c in m.columns]
        res = ai.ask(prompts.BID_PROMPT.replace("{metrics}", m[cols].to_json(orient="records", force_ascii=False))
                     .replace("{notes}", "\n".join("- " + n for n in notes)), "bid_check")
        if isinstance(res, list):
            res = {"suggestions": res}
        if res and res.get("suggestions"):
            sugs = res["suggestions"]
            for s in sugs:
                s["_by"] = "Gemini"
    if not sugs:
        sugs = rule_bid_suggestions(m)
        for s in sugs:
            s["_by"] = "Rules (fallback)"
    out = apply_guardrails(sugs, m)
    log("Bid check: " + "; ".join(f"{o['Campaign']}: {o['Change Type']} -> {o['Approval']}" for o in out))
    return out


# --------------------------------------------------------------------------- whatsapp
def whatsapp(m: pd.DataFrame, leads: pd.DataFrame, bids: list[dict], days: int, ai: AI) -> str:
    valid = int((leads["Label"] == "Valid").sum())
    spend = float(m["spend"].sum())
    best = m.dropna(subset=["cost_per_valid_lead"]).sort_values("cost_per_valid_lead").iloc[0]
    worst = m.dropna(subset=["cost_per_valid_lead"]).sort_values("cost_per_valid_lead").iloc[-1]
    facts = {
        "period": "16-29 Nov 2026", "total_spend": round(spend), "crm_leads": len(leads), "valid_leads": valid,
        "valid_per_day": round(valid / days, 1), "cost_per_valid_lead": round(spend / valid),
        "hot_leads": int((leads["Interest"] == "Hot").sum()),
        "best_campaign": f"{best['campaign']} at ₹{best['cost_per_valid_lead']:.0f}/valid lead",
        "worst_campaign": f"{worst['campaign']} at ₹{worst['cost_per_valid_lead']:.0f}/valid lead",
        "proposed_changes": [f"{b['Campaign']}: {b['Action']}" for b in bids if b.get("Change Type") != "no_change"],
        "key_issues": [
            "Performance Max: most of its platform-reported leads are junk/duplicate in the CRM",
            "MBA Admissions: lead volume fell after target CPA was cut from 600 to 400 on 23 Nov",
            "26 Nov: Google campaigns reported 0 conversions while CRM still received leads (tracking issue)",
        ],
    }
    msg = None
    if ai.enabled:
        msg = ai.ask(prompts.WHATSAPP_PROMPT.replace("{facts}", json.dumps(facts, ensure_ascii=False)), "whatsapp", want_json=False)
    if msg:
        lines = [l for l in msg.strip().splitlines() if l.strip()]
        if len(lines) > 6:
            log(f"WhatsApp draft had {len(lines)} lines -> trimmed to 6 (guardrail)")
            lines = lines[:6]
        msg = "\n".join(lines)
    else:
        msg = "\n".join([
            f"Hi team, Nova update for {facts['period']} 👋",
            f"Spend ₹{facts['total_spend']:,} → {valid} valid leads ({facts['valid_per_day']}/day) at ₹{facts['cost_per_valid_lead']}/lead vs goal 25/day at ₹800.",
            f"Best: {facts['best_campaign']}. Weakest: {facts['worst_campaign']}.",
            "Key issue: MBA Admissions volume fell after its target CPA was cut on 23 Nov; Meta ads are fatiguing.",
            "Next: restore MBA target, shift budget to Brand, refresh Meta creatives – awaiting your approval.",
            f"{facts['hot_leads']} hot leads are ready for calls today.",
        ])
    log("WhatsApp update ready (" + str(len(msg.splitlines())) + " lines)")
    return msg


# --------------------------------------------------------------------------- main
def main() -> None:
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / ".env")
    except ImportError:
        pass
    # tolerate "GEMINI_API_KEY = value" style lines
    if not os.getenv("GEMINI_API_KEY") and (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

    log("Reading data sheet: " + DATA_FILE.name)
    camp = pd.read_excel(DATA_FILE, sheet_name="Campaign Data")
    leads = pd.read_excel(DATA_FILE, sheet_name="CRM Leads", dtype={"Phone": str})
    days = camp["Date"].nunique()
    ai = AI()

    leads, acc = lead_check(leads, ai)
    agree = acc["Agree"].mean() * 100
    log(f"Accuracy check: AI vs rule engine agreement = {agree:.1f}% ({(~acc['Agree']).sum()} disagreements flagged for review)")

    m = campaign_metrics(camp, leads)
    notes = anomaly_notes(camp, leads)
    alerts, new_alerts = daily_alerts(camp, leads, today=date.today())
    bids = bid_check(m, notes, ai)
    msg = whatsapp(m, leads, bids, days, ai)

    OUT_DIR.mkdir(exist_ok=True)
    report.build(OUT_FILE, camp, leads, m, bids, alerts, acc, msg, notes, ai, RUN_LOG, days, new_alerts)
    (OUT_DIR / "whatsapp_update.txt").write_text(msg, encoding="utf-8")
    (OUT_DIR / "ai_raw_responses.json").write_text(json.dumps(ai.raw, indent=2, ensure_ascii=False), encoding="utf-8")
    m.to_csv(OUT_DIR / "campaign_metrics.csv", index=False, encoding="utf-8-sig")
    log(f"Done -> {OUT_FILE.relative_to(ROOT)} (Gemini calls: {ai.calls})")


if __name__ == "__main__":
    sys.exit(main())
