# Campaign Targeting Explorer

A Dash web app for **bank telemarketing campaign managers** planning the next term-deposit campaign. Four linked charts answer three questions: whom to call, when to call, and when to stop calling. The app opens with the UCI Bank Marketing file in `data/`, and you can upload another campaign export with the same columns.

**Live app:** `<your Render URL>`  ·  **Report:** `report/report.pdf`

## The four charts

Each chart has a headline that states its finding. The headline is computed from the data, so it changes when you filter.

| # | Question | Chart | Interaction |
|---|----------|-------|-------------|
| 1 | Which client groups subscribe, and how big are they? | **Custom D3 variable-width bars** (`SegmentMosaic`) | Group-by drop-down; **click a column to filter charts 2–4** |
| 2 | Did busy months bring more subscriptions? | Calls per month above subscription rate per month | **Click a month to filter charts 1, 3, 4** |
| 3 | After how many calls should we stop? | Subscription rate by calls per client | **Cap slider**: calls saved vs. subscriptions lost |
| 4 | Under which conditions do clients subscribe? | Rate heatmap of two attributes | Two attribute drop-downs |

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                                          # http://127.0.0.1:8050
```

### Upload format
- A CSV separated by `;` or `,`.
- It needs the UCI columns `y`, `job`, `age`, `month`, `campaign`, `poutcome`, `contact` and `euribor3m`. Chart 4 also uses `nr.employed` and `cons.conf.idx`.
- If the rows are in date order, as in the UCI file, the year is worked out from the month order. Otherwise months are grouped across years.

## Custom component (`segment_mosaic/`)

`SegmentMosaic` is a React function component that draws with D3 v7. Its source is `component_src/src/lib/components/SegmentMosaic.react.js`.

- Column **width** is the group's share of calls and **height** its subscription rate, so the **area** is proportional to subscriptions won.
- A dashed line marks the average. Columns above it are teal; columns below it are grey.
- Clicking a column writes the group into the `selected` prop through `setProps`. Dash callbacks read it to filter the other charts.

The built bundle and the generated Python class are committed, so **Node is not needed to run the app**. To rebuild after editing the JS:

```bash
cd component_src
npm install
npx webpack                                                        # -> ../segment_mosaic/segment_mosaic.min.js
mkdir -p segment_mosaic && dash-generate-components ./src/lib/components segment_mosaic -p package.json
cp segment_mosaic/SegmentMosaic.py segment_mosaic/metadata.json ../segment_mosaic/ && rm -rf segment_mosaic
```

## Deploy (Render, free tier)

1. Push this repository to GitHub.
2. On Render, choose **New → Blueprint** and pick the repo; Render reads `render.yaml`. Or create a Web Service with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:server --workers 1 --threads 4 --timeout 120`
3. Free instances sleep when idle, so the first load can take about a minute.

Keep `--workers 1`. Uploaded files are kept in the server's memory, and one worker keeps every request on the same copy.

## Repository layout

```
app.py              layout and callbacks (the four charts)
data_utils.py       reading, cleaning and summary tables
segment_mosaic/     custom component (built JS + generated Python class)
component_src/      React/D3 source, webpack config, package.json
assets/style.css    styling
data/               UCI Bank Marketing full file, 10% sample, variable notes
report/             IEEE report (LaTeX source, figures, PDF)
```

## Data and license

S. Moro, P. Cortez and P. Rita, "A data-driven approach to predict the success of bank telemarketing," *Decision Support Systems*, 62:22–31, 2014. Data from the UCI Machine Learning Repository, *Bank Marketing* (id 222), licensed under CC BY 4.0.
