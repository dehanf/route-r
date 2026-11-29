# Run ModelRoute locally

Use Python 3.10 or newer. From the repository root, create and activate a
virtual environment, then install the frontend and backend dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install fastapi uvicorn -r frontend/requirements.txt
```

Activate the same environment in each terminal. Run each of the following
blocks in its own PowerShell terminal, starting from the repository root.

**Model A**

```powershell
$env:MODEL_NAME = "model-a"
python -m uvicorn main:app --app-dir model-server --port 8000
```

**Model B**

```powershell
$env:MODEL_NAME = "model-b"
python -m uvicorn main:app --app-dir model-server --port 8001
```

**Inference router**

```powershell
python -m uvicorn main:app --app-dir router --port 8002
```

**Dashboard**

```powershell
cd frontend
python -m streamlit run app.py
```

Open [the dashboard](http://localhost:8501). Launch from `frontend/` so
Streamlit loads its theme. The frontend needs only this directory and
its own requirements. For a separately deployed frontend, set
`ROUTER_URL` to the router's base URL before starting Streamlit. The local
default is `http://localhost:8002`.

## Try a workload

1. Wait for all three service indicators to show **Healthy**. Start a
   workload with the default settings and watch the counters and charts
   update. Round Robin sends successive requests to alternating models.
2. Start another run, then select **Stop workload**. Existing requests can
   finish while the run drains. Check that total requests holds steady
   and active requests returns to zero. **Reset results** clears the run
   once it finishes.
3. Stop Model B and wait for its service indicator to show **Unavailable**.
   Start a Round Robin workload and look for HTTP 502 failures in the
   request history. Restart Model B and check that its status recovers.

Total requests counts all dispatched requests, including those still
active. Throughput counts successful responses per second. Latency and
model charts use successful router responses. Failed rows leave fields
blank when the router provides no model or latency details. The table
shows the last 100 completed requests in UTC. Each browser session holds
one run of up to 3,000 requests in memory, and starting a new run replaces
the previous results.

