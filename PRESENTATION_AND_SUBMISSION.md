# Presentation plan, submission checklist and team notes

## 1. Live presentation (7 minutes, 3 speakers)

| Time | Segment | Speaker | What to say and do |
|------|---------|---------|--------------------|
| 0:00–1:00 | Problem and user | **Member 1** | About 1 call in 9 succeeds, and one client was called 56 times. Our user is a bank's campaign manager, who decides whom to call, when, and how many times. Data: UCI Bank Marketing, 41k calls from 2008–2010, CC BY 4.0. Show the app URL. |
| 1:00–2:00 | Phase 1 to Phase 2 | **Member 1** | Show the Tableau screenshot (`report/figures/fig_tableau.png`). Name the four problems: rates without group sizes, counts instead of rates, years mixed together in the month chart, typed titles and no linking. |
| 2:00–3:15 | Demo: Chart 1 | **Member 2** | Width = share of calls, height = rate. Read the headline: students and retirees subscribe most, blue-collar workers least. Switch the grouping to **previous campaign outcome**: past successes subscribe at 65%. Mention the custom React + D3 build. |
| 3:15–4:15 | Demo: Chart 2 and linking | **Member 2** | May 2008 had 7,762 calls at 3.1% (ρ = −0.67). **Click the "retired" column** in Chart 1: the other charts and their headlines update. Clear filters, then **click a month bar** in Chart 2. |
| 4:15–5:15 | Demo: Chart 3 cap slider | **Member 3** | The rate falls from 13% after one call. Drag the slider to **4**: the headline says it saves 19% of calls and loses 7% of subscriptions. Drag it to **6**: saves 11%, loses 2%. |
| 5:15–6:00 | Demo: Chart 4 | **Member 3** | Subscription rate is 4.6× higher when Euribor is low; for age the gap is only 1.1×. Older clients were mostly called in the low-rate period. |
| 6:00–7:00 | Decisions and limits | **Member 3** | Put past successes, retirees and students first; spread calls across months; cap calls at about 4–6 and test the cap on part of the list. Limits: observational data, time and economy changed together with volume, one bank. |

**Likely questions to prepare for:**

- Why a custom chart instead of a plain bar chart? A bar chart hides group size; here the area of a column is proportional to subscriptions won.
- Why not one chart with two y-axes for Chart 2? Two y-scales can be set to make any two lines cross.
- How does a click in the D3 chart reach Python? Through `setProps({selected})`.
- Why are some bars in Chart 3 hidden? Call counts with fewer than 30 clients give noisy rates.
- How are the titles made? Each callback computes the headline from the filtered data.

**Backup:** the night before, record a 3-minute screen capture of this walkthrough and keep `report/figures/overview.png` at hand. Open the Render URL about 10 minutes before the slot, because the free tier sleeps.

## 2. Submission checklist

- [ ] Push the repo to GitHub. All three members should commit their own parts, because repository history is graded.
- [ ] Deploy on Render (see README), paste the URL into `report/report.tex` (line with `YOUR-APP`) and into the GitHub URL line, and recompile.
- [ ] Replace "Member One/Two/Three" and the course name in the report.
- [ ] Re-open the live URL in a private window just before submitting.
- [ ] Submit: report PDF, live URL, GitHub link, contribution statements.

## 3. Contribution statement template (each member writes their own, truthfully)

> **[Name]**: I was responsible for [e.g. the SegmentMosaic React/D3 component and its Dash wiring / data cleaning and Charts 2–3 / Chart 4, deployment and the report's Charts section]. I also [reviewed X, wrote Y sections of the report, presented Z]. Main commits: [links].

A balanced split that matches the presentation:

- **Member 1:** dataset, cleaning, the Phase 1 Tableau draft and the What section.
- **Member 2:** Chart 1 (the custom component), Chart 2, and linking callbacks.
- **Member 3:** Charts 3 and 4, upload, deployment, Use Case and Conclusion.
