# Demo video script (target 2:45, hard limit 3:00)

**Before recording:** open VS Code with `agent.py` and `prompts.py`, a terminal in the project folder, and the
Google Sheet (imported `output/Nova_Institute_Report.xlsx`) in a browser tab. Delete the `state/` folder so the alerts
show as new. Hide the `.env` file. **Never show your API key on screen.**

---

### 0:00 – 0:20 | Intro (show the README or VS Code)
> "Hi, I'm Sarvesh. This is my AI agent for Nova Institute. It reads the campaign data, sends it to Google Gemini,
> and writes four things back into the sheet: lead labels, bid suggestions with a change log, alerts, and a WhatsApp
> update for the client. It all runs from one command."

### 0:20 – 0:55 | Run it (terminal)
Type `py agent.py` and press Enter. While it runs (about 2 min, so **cut or speed up the wait in editing**):
> "The prompts are saved in prompts.py." *(Show prompts.py for 3 seconds.)*
> "The exact rules, like phone cleaning and duplicates, are done in code, because code is 100% reliable for those. Gemini handles
> the language part: gibberish names, off-topic enquiries, and Hot/Warm/Cold, including Hinglish like 'Admission process kya hai'.
> If there's no API key, it falls back to rules so it never breaks."

When it finishes, point to the log lines: *Lead check 304 Valid / 99 Junk / 33 Duplicate*, *13 alerts newly raised*, *Gemini calls: 4*.
Then run `py agent.py` again **or** just say:
> "If I run it again, it raises 0 new alerts, because each alert is raised only once."

### 0:55 – 1:40 | The sheet (browser)
1. **Summary tab.** Click a cell to show it's a formula.
   > "The whole account is at 21.7 valid leads a day at ₹543. Cost is fine, but volume is under the 25 goal. Brand is the
   > cheapest at ₹204 per valid lead, and Performance Max is the worst at ₹1,544."
2. **Daily tab chart.** > "Valid leads drop from about 25 a day in week 1 to 18 in week 2."
3. **CRM Leads tab.** Scroll to the Label, Interest and Reason columns.
4. **Bid Suggestions → Change Log.** > "Every suggestion goes to the change log as pending human approval. None of them were
   within 5%, so nothing was auto-approved, and the Meta creative change is only a recommendation, because AI never edits ads."
5. **Alerts tab.** > "For example, on 26 November all three Google campaigns got clicks but 0 conversions, while the CRM
   still received leads. That's a tracking problem, not a performance problem."
6. **WhatsApp Update tab.** 6 lines.

### 1:40 – 2:35 | The decision I disagree with (Bid Suggestions, Performance Max row)
> "One decision I disagree with: the agent wants to **pause Performance Max**. I understand why: only 37 of its 114 leads are
> valid, it costs ₹1,544 per valid lead, and it set off 9 of the 13 alerts.
> But we're already 3.3 leads a day short of the goal, and pausing removes another 2.6 valid leads a day. The pause also
> drops total daily budget from ₹13,500 to ₹11,000, even though the prompt said to keep the total the same.
> I'd cut PMax from ₹4,000 to ₹2,000, move ₹800 to Brand (it's losing 35% impression share to budget at ₹204 a lead) and ₹1,200 to MBA Admissions,
> and restore MBA's target CPA to ₹600. The ₹400 cut on 23 November dropped its valid leads from 51 to 18 a week.
> That gets us back to about 25 valid leads a day. And it's exactly why the rules require human approval for a pause."

### 2:35 – 2:50 | Close
> "Next I'd import valid CRM leads into Google Ads as offline conversions, so bidding learns from valid leads instead of junk form fills.
> The code, review and sheet are linked in my submission. Thanks!"
