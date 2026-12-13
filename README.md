# Campaign Targeting Explorer

A Dash web app for **retail-bank telemarketing campaign managers** planning the next term-deposit campaign. Upload a campaign call log (for example the UCI Bank Marketing file in `data/`). Four linked, interactive charts then answer three questions: who to call, when to call, and when to stop calling.

**Live app:** `<your Render URL>`  ·  **Report:** `report/report.pdf`

## The four charts

| # | Question | Idiom | Interaction |
|---|----------|-------|-------------|
| 1 | Which client segments convert best, and how big are they? | **Custom D3 variable-width bar (Marimekko-style) chart**, `SegmentMosaic` | Segment dropdown, hover tooltip, **click a column to filter charts 2–4** |
| 2 | Did months with more calls produce proportionally more subscriptions? | Aligned bar + line (shared month axis) | Hover tooltip, **click a month to filter charts 1, 3, 4** |
| 3 | After how many calls to one client does another call stop paying off? | Bar chart with 95% Wilson intervals | **Cap slider** (calls saved vs. subscriptions lost), count-column dropdown |
| 4 | Which combinations of two numeric attributes have high conversion? | Binned 2-D heatmap (colour = rate) | x / y dropdowns, hover tooltip |

Each chart's title is computed from the uploaded data, so it always states the current takeaway.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                                          # http://127.0.0.1:8050
```

Then drag `data/bank-additional-full.csv` (or the 10% sample) into the upload box, or click **Use the UCI Bank Marketing file**.

### Upload format
- CSV (`;` or `,` separated) or XLSX.
- It needs one yes/no outcome column (`y` is preferred), at least one categorical column and at least two numeric columns.
- A `month` column (or any column with `date` in its name) turns on the time chart.
- If the rows are in date order, as in the UCI file, the year is inferred. Otherwise the data are grouped by calendar month.

## Custom component (`segment_mosaic/`)

`SegmentMosaic` is a React function component that draws with D3 v7. Its source is in `component_src/src/lib/components/SegmentMosaic.react.js`.

- Column **width** shows the segment's share of calls, **height** its conversion rate, and **area** the number of subscriptions it won.
- A dashed line marks the overall conversion rate. Columns above it are teal; columns below it are grey.
- Clicking a column writes the category into the `selected` prop through `setProps`, which Dash callbacks read to filter the other charts.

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
2. On Render, choose **New → Blueprint**, pick the repo, and Render reads `render.yaml`. Alternatively, create a Web Service with:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:server --workers 1 --threads 4 --timeout 120`
3. Free instances sleep after inactivity, so the first load can take about a minute. Open the URL shortly before you submit and before you present.

Keep `--workers 1`. Uploaded data are cached on the server per upload, and one worker keeps every request on the same cache.

## Repository layout

```
app.py              Dash layout + callbacks
data_utils.py       upload parsing, cleaning, role inference, aggregations
segment_mosaic/     custom component (built JS + generated Python class)
component_src/      React/D3 source, webpack config, package.json
assets/style.css    styling
data/               UCI Bank Marketing (bank-additional) full file, 10% sample, variable notes
report/             IEEE report (LaTeX source, figures, PDF)
```

## Data and license

S. Moro, P. Cortez and P. Rita, "A data-driven approach to predict the success of bank telemarketing," *Decision Support Systems*, 62:22–31, 2014. The data come from the UCI Machine Learning Repository, *Bank Marketing* (id 222), and are licensed under CC BY 4.0.
