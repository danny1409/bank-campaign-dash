# Presentation plan, submission checklist and team notes

## 1. Live presentation (7 minutes, 3 speakers)

| Time | Segment | Speaker | What to say and do |
|------|---------|---------|--------------------|
| 0:00–1:00 | Problem and user | **Member 1** | About 1 call in 9 succeeds, and some clients were called 56 times. Our user is a bank's campaign manager, who decides whom to call, when, and how many times. Data: UCI Bank Marketing, 41k calls from 2008–2010, CC BY 4.0. Show the app URL. |
| 1:00–2:15 | Demo: upload and Chart 1 | **Member 1** | Drag `bank-additional-full.csv` into the upload box and open "Cleaning steps". In Chart 1, explain that width = share of calls, height = rate, and area = subscriptions. Students and retirees convert at 2–3×, while blue-collar clients are 22% of calls at 6.9%. Switch the dropdown to **poutcome**: prior successes convert at 65%. Mention the custom React + D3 build. |
| 2:15–3:30 | Demo: Chart 2 and linking | **Member 2** | The busiest month, May 2008, had 7,762 calls at 3.1% (ρ = −0.67). **Click the 2009-04 bar**: Chart 1 and the KPIs update. Reset, then **click the "retired" column** in Chart 1: Charts 2–4 update. |
| 3:30–4:45 | Demo: Chart 3 cap slider | **Member 2** | The rate falls from 13% on the first call, and the error bars widen. Drag the slider to **4**: saves 19% of calls, loses 7% of subscriptions. Drag it to **6**: saves 11%, loses 2%. |
| 4:45–5:45 | Demo: Chart 4 and insights | **Member 3** | Age × Euribor: calls in the lowest-rate third converted at 24% versus 5% in the highest third, so the economic climate dominates. Change y to **duration** to show the leakage caveat: duration is only known after the call. |
| 5:45–7:00 | Decision support and limits | **Member 3** | Recommendations: put prior successes, retirees and students first; spread volume across months; cap attempts at about 4–6 and A/B test the cap. Limits: observational data, time and climate confounded with volume, one bank. |

**Likely questions to prepare for:**

- Why a custom chart instead of a Plotly bar chart? A bar chart hides segment size, and area here equals subscriptions won.
- Why not a dual axis in Chart 2? Two arbitrary y-scales create false crossings.
- How does the upload stay generic? Column roles are inferred from data types.
- How does the click reach Python? Through `setProps({selected})`.
- Why Wilson intervals? Small counts beyond about 10 calls.

**Backup:** the night before, record a 3-minute screen capture of exactly this walkthrough and keep `report/figures/overview.png` on a USB stick or in the slide deck. Open the Render URL about 10 minutes before the slot, because the free tier sleeps.

## 2. Submission checklist

- [ ] Push the repo to GitHub. All three members should commit their own parts, because repository history is graded.
- [ ] Deploy on Render (see README), paste the URL into `report/report.tex` (line with `YOUR-APP`) and into the GitHub URL line, and recompile.
- [ ] Replace "Member One/Two/Three" and the course name in the report.
- [ ] **Edit the red "Changes since the Tableau draft" paragraph** so it matches what your draft actually contained.
- [ ] Re-open the live URL in a private window just before submitting.
- [ ] Submit: report PDF, live URL, GitHub link, contribution statements.

## 3. Contribution statement template (each member writes their own, truthfully)

> **[Name]**: I was responsible for [e.g. the SegmentMosaic React/D3 component and its Dash wiring / the data cleaning pipeline and Charts 2–3 / Chart 4, deployment and the report's Charts section]. I also [reviewed X, wrote Y sections of the report, presented Z]. Main commits: [links].

A balanced split that matches the presentation:

- **Member 1:** dataset, cleaning, the What section, and Chart 1 (the custom component).
- **Member 2:** user and tasks (the Why section), Charts 2 and 3, and linking callbacks.
- **Member 3:** Chart 4, upload and role inference, deployment, Use Case and Conclusion.

## 4. Tableau draft (milestone 1), if not done yet

Build the same four views in Tableau from `bank-additional-full.csv`:

1. A bar chart of `AVG([y]="yes")` by job, sorted. (The custom chart replaces this in Dash.)
2. A dual-axis chart of record count and rate by month. (In Dash this becomes two aligned panels.)
3. A bar chart of rate by `campaign`, with a parameter for the cap.
4. A scatter of age vs. euribor3m coloured by y. (In Dash this becomes a binned heatmap.)

Use dashboard filter actions so a click on chart 1 filters the others. These are exactly the differences that the report's "changes since the draft" paragraph describes.
