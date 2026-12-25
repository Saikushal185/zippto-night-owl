# Streamlit readiness

The Phase 6 checks ran locally. No cloud app was created and no public URL was tested.

## Streamlit Community Cloud settings

In [Community Cloud](https://share.streamlit.io/), select **Create app** and **Yup, I have an app**. Choose **Paste GitHub URL** and paste the [dashboard entrypoint](https://github.com/Saikushal185/zippto-night-owl/blob/main/dashboard/app.py). The repository is public.

Use branch `main`, entrypoint `dashboard/app.py` and Python 3.14, matching the checked environment. Use [Advanced settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) to confirm the Python version. The app requires no secrets or customer-level source files.

[Community Cloud's dependency search](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) checks the entrypoint directory first. [Viewer requirements](../dashboard/requirements.txt) pin Streamlit. [Build requirements](../requirements.txt) reuse that pin and add DuckDB and ReportLab. The shared configuration leaves the server address to the launcher.

## Local reproduction

Start in the repository root with a fresh Python 3.14 virtual environment activated.

```powershell
python -m pip install -r dashboard/requirements.txt
python -m pip check
python -m unittest test_dashboard test_ask
streamlit run dashboard/app.py --server.address=127.0.0.1 --server.port=8517
```

Use the explicit loopback address for local checks. The dashboard reads its aggregate and stylesheet from its own folder. Keep the checked-in reports alongside it, including the forecast SVG. No private archive or build step is needed to open the app.

## Evidence and remaining checks

The initial console launch failed because the app assumed Python could import the repository root. The entrypoint now resolves its parent directory before importing the dashboard modules. The regression test starts isolated Python without the project on its import path.

A fresh Windows environment with Streamlit 1.68.0 and its dependencies passed the nine viewer tests. DuckDB and ReportLab were absent. In a temporary copy without the archive, a local browser verified 29,343 orders, the Q12 response, and the mobile forecast diagram and weekly table. The test used the console launcher and a loopback address.

After deployment, check the Linux build logs and cold start. Open the app signed out. Confirm that the three tabs load, filters and reset work, and the full-study results stay independent of purchase filters. Test Q12 and a SQL link, then verify PDF access from a second session. Local tests cannot establish public access.
