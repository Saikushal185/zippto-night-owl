# Streamlit deployment

The [live dashboard](https://zippto-night-owl-io.streamlit.app/) opened without a login. The checks below cover both local reproduction and the public app.

## Streamlit Community Cloud settings

In [Community Cloud](https://share.streamlit.io/), select **Create app** and **Yup, I have an app**. Choose **Paste GitHub URL** and paste the [dashboard entrypoint](https://github.com/Saikushal185/zippto-night-owl/blob/main/dashboard/app.py). The repository is public.

Use branch `main`, entrypoint `dashboard/app.py` and Python 3.14, matching the checked environment. Use [Advanced settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) to confirm the Python version. The app requires no secrets or customer-level source files.

[Community Cloud's dependency search](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) checks the entrypoint directory first. [Viewer requirements](../dashboard/requirements.txt) pin Streamlit. [Build requirements](../requirements.txt) reuse that pin and add DuckDB and ReportLab. The shared configuration leaves the server address to the launcher.

## Local reproduction

Start in the repository root with a fresh Python 3.14 virtual environment activated.

```powershell
python -m pip install -r dashboard/requirements.txt
python -m pip check
python -m unittest tests.test_dashboard tests.test_ask
streamlit run dashboard/app.py --server.address=127.0.0.1 --server.port=8517
```

Use the explicit loopback address for local checks. The dashboard reads its aggregate and stylesheet from its own folder. Keep the checked-in reports alongside it, including the forecast SVG. No private archive or build step is needed to open the app.

## Local checks

The initial console launch failed because the app assumed Python could import the repository root. The entrypoint now resolves its parent directory before importing the dashboard modules. The regression test starts isolated Python without the project on its import path.

A fresh Windows environment with Streamlit 1.68.0 and its dependencies passed the nine viewer tests. DuckDB and ReportLab were absent. In a temporary copy without the archive, a local browser verified 29,343 orders, the Q12 response, and the mobile forecast diagram and weekly table. The test used the console launcher and a loopback address.

## Signed-out checks on Streamlit Community Cloud

- **Overview** showed 29,343 night deliveries by default, 173,726 across all hours and 287 for Hyderabad at night in week 8 in the control group. The daily breakdown and definitions opened. Clearing all cities showed a recovery message and Reset restored the default.
- **Report, CFO memo and SQL** showed the full-study Q6 margins of −₹24.36 at night and ₹94.88 by day even with filters applied. Both downloaded PDFs matched the repository files by SHA-256.
- **Ask the Data** returned 0.746706 night orders per assigned user with free delivery and 0.650129 in control, a 14.85% lift. The answer linked to [Q12 SQL](../sql/q12.sql) and included users with zero orders.
- **Daytime and forecast** showed 14,152 projected night orders over four weeks. The expanded table showed 3,538 orders per week.
