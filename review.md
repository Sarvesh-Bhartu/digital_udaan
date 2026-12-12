# Review of the AI agent's work – Nova Institute (16–29 Nov 2026)

**Where things stand:** ₹1,64,922 spent → 436 CRM leads → **304 valid (69.7%)** = **21.7 valid leads/day at ₹543 per valid lead**. Cost is well inside the ₹800 goal, but **volume is below the 25/day goal**. Week 1 averaged 25.4/day (178 valid); week 2 fell to 18.0/day (126 valid).

## What I agree with
- **Lead check.** The agent labelled 304 Valid, 99 Junk and 33 Duplicate, plus 93 Hot, 136 Warm and 75 Cold. Gemini's labels matched my rule engine on all 436 leads (100%). It also read the Hinglish message "Admission process kya hai?" correctly as Hot.
- **MBA Admissions: restore Target CPA ₹400 → ₹600** (+50%, so it goes to a human). After the cut on 23 Nov, impression share lost to rank went from ~45% to 81.6%. Weekly spend fell from ₹32,714 to ₹12,486 and valid leads from 51 to 18. Week-1 cost per valid lead (CPVL) at ₹600 was ₹641, still under the goal. The cut alone explains most of the drop in volume.
- **Meta: refresh the creatives.** Frequency went from 1.38 to 3.77, clicks/day from 592 to 253, and valid leads from 59 to 37 week on week. The agent only recommended this and did not touch any ads, which is what the agency rules require.
- **Guardrails worked.** None of the 4 suggestions was within the 5% limit, so every one went to the Change Log as *Pending human approval*. The 13 alerts were raised once each. A second run raised 0 new alerts.

## What I would change
- **Do not pause Performance Max. Cut it to ₹2,000/day instead.** PMax is the worst campaign: 37 of 114 CRM leads were valid (32.5%), CPVL was ₹1,544, and it triggered 9 of the 13 alerts. But we are already 3.3 leads/day short of the goal, and pausing it removes another ~2.6 valid leads/day. Cutting the budget keeps some of that volume while we fix lead quality.
- **The Brand budget increase is too big.** The agent proposed ₹1,500 → ₹3,000 (+100%). Brand loses 34.6% impression share to budget, so it can only absorb roughly +55% more spend (impression share 60.9% + 34.6% lost to budget), about ₹2,300/day. Brand searches are limited, so the rest would go unspent.
- **Keep the total budget the same.** The agent's plan adds +₹1,500 to Brand and −₹4,000 for the PMax pause. That cuts total daily budget from ₹13,500 to ₹11,000 and leaves money unused, even though the prompt asked it to keep the total.

## What it missed
- **Tracking outage on 26 Nov.** All 3 Google campaigns logged 0 conversions (387 clicks), yet the CRM got 14 valid leads from them that day. Smart bidding (tCPA, Maximize Conversions) learned from that zero day. The agent raised the alerts but did not make "fix tracking" an action.
- **PMax optimises for junk.** Google counted 274 PMax conversions, but only 37 were valid (7.4×). The real fix is to import valid CRM leads as offline conversions so bidding targets valid leads instead of form fills.
- **PMax overspent: ₹5,612 on 20 Nov (140% of budget)** with only 2 valid leads that day.
- **Follow-up on Hot leads.** There are 93 Hot leads (37 from Brand) who asked for a call, a visit or how to apply. The fastest extra admissions come from calling them back the same day, which costs no ad spend.

## First 3 changes for this client
1. **Restore MBA Admissions to tCPA ₹600 and fix conversion tracking.** Also import valid CRM leads as offline conversions. If MBA returns to its week-1 rate of 7.3 valid/day (now 2.6), that adds about +4.7/day.
2. **Rebalance the ₹13,500/day without changing the total:** PMax ₹4,000 → ₹2,000, Brand ₹1,500 → ₹2,300, MBA ₹5,000 → ₹6,200 (it was losing ~10% impression share to budget at tCPA ₹600), Meta stays at ₹3,000. Expected effect: Brand +~3.9/day at ~₹204 and PMax −~1.3/day. Together with change 1, that brings the account back to **≈25 valid leads/day at roughly ₹550–600 CPVL**.
3. **Meta lead quality and creatives.** Refresh the creatives (frequency 3.77). Switch the lead form to "Higher intent" with phone verification to cut the 26 junk and 13 duplicate Meta leads. Set a same-day callback target for Hot leads.
