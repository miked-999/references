# Fly.io Deployment

App URL: **https://references-graph.fly.dev**

## First-time setup

```bash
brew install flyctl
fly auth login

fly launch --no-deploy           # reads fly.toml, creates app
fly volumes create data_vol --region lhr --size 1
fly deploy
```

## Loading data

After deploy the volume is empty. Import via curl:

```bash
curl -X POST 'https://references-graph.fly.dev/api/import?truncate=true&db=sample_data' \
  -F 'file=@data/reports.json'

curl -X POST 'https://references-graph.fly.dev/api/import?truncate=true&db=smr_data' \
  -F 'file=@data/combined_import.json'
```

Or use the ⚙️ Settings → Import JSON in the UI.

## Day-to-day

| Task | Command |
|------|---------|
| Redeploy after code changes | `make fly-deploy` |
| View logs | `make fly-logs` |
| Stop machine manually | `fly machine stop` |
| Start machine manually | `fly machine start` |
| Open app in browser | `fly open` |

## How it runs

- Machine **sleeps automatically** after ~5 min of no traffic (free, no action needed)
- Machine **wakes automatically** on the next request (~2s cold start)
- **Data persists** on the volume across sleeps and redeploys
- Volume costs ~$0.15/GB/month; compute is free while sleeping

## Tear down completely

```bash
fly apps destroy references-graph
fly volumes destroy vol_rk1p5pm96p1nz7k4   # volume ID from creation output
```
