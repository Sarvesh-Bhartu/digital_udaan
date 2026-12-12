# Nova Institute – AI Campaign Agent (Digital Udaan AI Automation assignment)

A Python agent that reads the campaign data sheet, sends it to **Google Gemini**, and writes its results back into a
workbook you can import into Google Sheets. **One command runs everything:** `python agent.py`.

## What it produces (`output/Nova_Institute_Report.xlsx`)
| Tab | What it is |
|---|---|
| **Summary** | Key metrics per campaign (spend, CTR, CPC, valid/junk/duplicate, **cost per valid lead**, valid leads/day, goal check). These are live formulas, not typed numbers. |
| **Daily** | Day-by-day spend, valid leads, CPVL (formulas) plus a **spend vs valid leads chart** |
| **Bid Suggestions** | One action per campaign, with the agency rule applied (auto-approved ≤5% / needs human approval / recommendation only) |
| **Change Log** | Every suggestion is logged as *PENDING human approval* (or auto-approved) **before** anything is applied |
| **Alerts** | Clicks but 0 leads; CPVL > ₹1,200; spend > 120% of budget. Each one is raised **once**, only for days that have ended |
| **WhatsApp Update** | Client message, ≤6 lines (the code enforces the limit) |
| **CRM Leads** | Original leads + **Label**, **Interest**, Reason, Labelled By |
| **Accuracy Check** | AI labels vs a deterministic rule engine: agreement % and a list of disagreements to review |
| **Agent Notes / AI Prompts** | Anomalies detected, run log, and the exact prompts used |

## How the agent works
1. **Read** `Nova Institute Campaign Data.xlsx` (Campaign Data + CRM Leads).
2. **Lead check.** Code applies the exact rules: phone cleaning (+91, spaces, dashes), 10 digits starting 6–9, dummy numbers, and duplicates in time order. Gemini judges what needs language understanding: test/gibberish names, whether the enquiry is about MBA/PGDM/EMBA, and the Hot/Warm/Cold interest level (it understands Hinglish). To keep cost and rate-limit use low, only unique names and unique course+message pairs are sent, which takes 2 API calls.
3. **Self-check.** Every lead is also labelled by a keyword rule engine, and any disagreement is flagged in *Accuracy Check*. Fixes confirmed by a human go back into `prompts.py`. That is how the agent's accuracy is measured and improved.
4. **Alerts.** Checked per campaign per day. Already-raised alerts are stored in `state/alerts_state.json`, so a rerun never repeats them.
5. **Bid check.** Gemini gets the campaign metrics and the anomalies the code detected (tCPA change, tracking gap, overspend, frequency) and proposes one action per campaign. A **guardrail layer in code** then enforces the agency rules, whatever the AI says.
6. **Change Log.** Every suggestion is logged with an approval status. Nothing is applied automatically.
7. **WhatsApp update.** Gemini writes it from computed facts only, and the code trims it to 6 lines if needed.

**No API key / API error →** every AI step falls back to the rule-based logic, so the agent always finishes.
If the configured model has been retired (HTTP 404), the agent moves to the next model in its fallback list.

## Setup
```bash
pip install -r requirements.txt
cp .env.example .env        # then paste your key: GEMINI_API_KEY=...
python agent.py             # on Windows: py agent.py
```
- Get a free key at https://aistudio.google.com/apikey
- Optional: `GEMINI_MODEL=gemini-3.5-flash` in `.env` (this is the default).
- Offline / rule-based run: `AGENT_OFFLINE=1 python agent.py`
- To re-raise all alerts from scratch, delete the `state/` folder.

## Import into Google Sheets
Google Drive → New → File upload → `output/Nova_Institute_Report.xlsx` → open with Google Sheets
(or File → Import → Replace spreadsheet). The formulas and the chart recalculate in Sheets.
Then Share → *Anyone with the link can view*.

## Files
- `agent.py`: the agent pipeline (lead check, alerts, bid check + guardrails, WhatsApp, accuracy)
- `prompts.py`: all AI prompts (saved in code)
- `report.py`: writes the workbook (formula Summary/Daily tabs, chart, Change Log)
- `review.md` / `review.docx`: one-page review of the agent's results (Part 3)
- `demo_script.md`: 3-minute demo video script (Part 4)
