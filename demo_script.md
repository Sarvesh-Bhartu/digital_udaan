# Demo video – step-by-step guide and script (≤ 3:00)

The agent run takes about **70 seconds**. You talk over the code while it runs, so you don't need to edit the video.

---

## PART A – Preparation (before you press record, ~10 min)

### A1. Upload the Google Sheet FIRST
The run in the video overwrites `output/Nova_Institute_Report.xlsx`, and Gemini's bid wording can change from run to run.
Upload the current file now, so your submitted Sheet matches your review. (Steps: see PART C at the end.)

### A2. Set up VS Code
1. Open VS Code with the folder `digital_udaan_assignment`.
2. **Close the `.env` tab** if it's open (it shows your API key). Never click `.env` while recording.
3. Open these tabs, in this order: `README.md`, `prompts.py`, `agent.py`.
4. Open the terminal: menu **Terminal → New Terminal** (or `` Ctrl+` ``). It opens PowerShell in the project folder.
5. Make the font bigger so it's readable on video: press `Ctrl+=` two or three times.
6. Clear the alert memory so the alerts show as "new" in the video. Type `Remove-Item -Recurse -Force state` in the terminal and press Enter. (If it says the path doesn't exist, that's fine.)
7. Type `cls` and press Enter to clear the terminal.

### A3. Set up the browser
1. Open Chrome with your **Google Sheet** (the converted Google Sheets version) in tab 1.
2. Click through the tabs once so they load: Summary, Daily, Bid Suggestions, Change Log, Alerts, WhatsApp Update, CRM Leads.
3. End on the **Summary** tab.

### A4. Recording tool (free, built into Windows 11): Snipping Tool
1. Press the **Windows key**, type **Snipping Tool**, open it.
2. Click the **video camera icon (Record)** → **+ New**.
3. Drag to select the **whole screen** (you'll switch between VS Code and Chrome).
4. Don't press Start yet. Have VS Code in front.
   (Alternative: **Clipchamp** → "Record & create" → Screen, which also lets you trim the video.)

**Rate-limit tip:** the free Gemini key has a per-minute limit. Wait **at least 1 minute** between runs. Do at most **one practice run**.
If a limit is hit mid-run, the agent retries by itself, and if the retry also fails it falls back to rules. Either way it still finishes.

---

## PART B – Recording: what to click and what to say

### 0:00 – 0:15 | Intro (VS Code, `README.md` tab visible)
Click **Start** in Snipping Tool, wait for the 3-2-1 countdown.
> **Say:** "Hi, I'm Sarvesh. This is my AI agent for Nova Institute's ad campaigns. It reads the campaign data and the CRM leads,
> sends them to Google Gemini, and writes four outputs back into the sheet: lead labels, bid suggestions with a change log,
> alerts, and a WhatsApp update for the client. It all runs from one command."

### 0:15 – 0:20 | Start the run (click inside the terminal)
Type and press Enter:
```powershell
py agent.py
```
> **Say:** "I'll start it now. It takes about a minute, so meanwhile here's how it works."

### 0:20 – 1:25 | Talk over the code while it runs
1. Click the **`prompts.py`** tab and scroll slowly.
   > **Say:** "All the AI prompts are saved in the code, in prompts.py. There's one for lead names, one for the enquiry
   > messages, one for bid suggestions, and one for the WhatsApp update."
2. Click the **`agent.py`** tab. Press `Ctrl+F`, type `def clean_phone`, press Enter.
   > **Say:** "I split the work. The exact rules are in code, because code gets them right 100% of the time: removing +91 and dashes,
   > 10 digits starting with 6 to 9, dummy numbers, and duplicates in time order. Gemini does the parts that need language
   > understanding: spotting gibberish names, off-topic enquiries like 11th admission or SEO spam, and Hot, Warm or Cold interest.
   > It even understands Hinglish, like 'Admission process kya hai'."
3. `Ctrl+F` → type `def apply_guardrails` → Enter.
   > **Say:** "Gemini only suggests bid changes. This guardrail code enforces the agency rules whatever the AI says:
   > a bid or target change of up to 5% is auto-approved. A bigger change, any budget change, or a pause needs human approval.
   > Creative changes are only recommendations. The AI never edits ads."
4. `Ctrl+F` → type `def daily_alerts` → Enter.
   > **Say:** "Alerts are checked per campaign per day: clicks but zero leads, cost per valid lead over 1,200 rupees, or spend
   > over 120% of budget. Each alert is stored in a state file, so it's raised only once, and only for days that have ended."
5. Stay on `agent.py`.
   > **Say:** "There's also a self-check. Every AI label is compared with a rule engine, and disagreements are listed for review.
   > And if there's no API key, everything falls back to rules, so it never breaks."

### 1:25 – 1:35 | Show the result (click the terminal; scroll up a little if needed)
When you see `Done -> output\Nova_Institute_Report.xlsx`:
> **Say:** "It's done. 436 leads: 304 valid, 99 junk, 33 duplicates. 13 alerts raised. All four Gemini outputs are written into the workbook."
(If you see a `429` line, add: "It hit the free-tier rate limit there, retried, and carried on.")

### 1:35 – 2:20 | Tour the Google Sheet (switch to Chrome with `Alt+Tab`)
1. **Summary** tab. Click cell **O9** (TOTAL Cost / Valid Lead) so the formula shows in the formula bar.
   > **Say:** "This Summary is all formulas over the raw data and the labelled leads. Overall it's 21.7 valid leads a day at
   > 543 rupees per valid lead. Cost is well within the 800 goal, but volume is short of 25 a day. Brand is the cheapest at 204 rupees
   > per valid lead. Performance Max is the worst at 1,544, because only 37 of its 114 leads are valid."
2. **Daily** tab. Point at the chart.
   > **Say:** "Day by day, valid leads fall from about 25 a day in week one to 18 in week two."
3. **CRM Leads** tab. Scroll right to columns **K–N** (Label, Interest, Reason).
   > **Say:** "Every lead now has a label, an interest level, and the reason for it."
4. **Alerts** tab.
   > **Say:** "For example, on 26 November all three Google campaigns got clicks but zero conversions, while the CRM still got
   > leads. That's a tracking problem, not a performance problem."
5. **Change Log** tab. Point at the **Status** column.
   > **Say:** "Every suggestion is logged here as pending human approval before anything is applied."
6. **WhatsApp Update** tab.
   > **Say:** "And this is the client update, kept to six lines or fewer."

### 2:20 – 2:50 | The decision I disagree with (**Bid Suggestions** tab, Brand row)
Click the **Bid Suggestions** tab and point at the **Google Search – Brand** row.
> **Say:** "One decision I disagree with: the agent wants to double Brand's budget from 1,500 to 3,000 rupees a day.
> The logic makes sense, because Brand is our cheapest campaign and it loses 35% of impression share to budget. But brand searches are limited.
> At 61% impression share it spends about 1,490 a day, so even at full share it can only spend around 2,300.
> About 700 rupees a day would go unspent. I'd set Brand to 2,300 and put the rest into MBA Admissions, after restoring its
> target CPA to 600. Cutting it to 400 on 23 November dropped its valid leads from 51 to 18 a week. That's exactly why budget changes
> need human approval."

*(If your live run says "Pause" for Performance Max instead, add one line: "It also wants to pause Performance Max. I'd cut
it to 2,000 instead, because we're already short of 25 leads a day.")*

### 2:50 – 3:00 | Close
> **Say:** "Next I'd import valid CRM leads into Google Ads as offline conversions, so bidding learns from real leads instead of junk.
> The code, the sheet and my review are in the submission. Thank you!"

Click **Stop** in Snipping Tool (or press the red stop button). The video saves automatically to `Videos\Screen Recordings`.
Check it's **under 3:00**. If it's over, record again and speak a bit faster through the code part.

### After recording
Put the repo outputs back to the submitted version (the video run overwrote them):
```powershell
git checkout -- output
```

---

## PART C – Submission (Google Form)

1. **Google Sheet link.** Go to drive.google.com and click **New → File upload**. Choose `output\Nova_Institute_Report.xlsx`.
   Double-click the uploaded file, then **File → Save as Google Sheets**. Open the **Daily** tab and check the chart is there.
   If it isn't, select **A1:C15**, then **Insert → Chart → Chart type: Combo chart**.
   Then **Share → General access → "Anyone with the link" → Viewer → Copy link**.
2. **Agent link.** `https://github.com/Sarvesh-Bhartu/digital_udaan`
3. **One-page review.** Upload `review.pdf` to Drive. Right-click it, choose **Share → "Anyone with the link" → Viewer → Copy link**.
4. **Demo video.** Upload the .mp4 from `Videos\Screen Recordings` to Drive and share it the same way.
5. **PPC campaign plan.** Leave blank (you're applying for AI Automation only).
6. **Role:** choose **AI Automation intern**. Fill in the CV link, marks and the declaration, and upload the signed consent form PDF (max 1 MB).
7. **Before you submit:** open every link in an **incognito window** to confirm it opens without signing in.
