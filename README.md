# Model Benchmarking on Microsoft Foundry

Compares models deployed in a Microsoft Foundry project on **average latency**, **average tokens** and **estimated cost**, using a shared set of test prompts. Based on the Chapter 4 "Exploring Model Catalog and Evaluation" sample, updated for `azure-ai-projects` 2.x.

## Example output

```
gpt-4o Results:
  Average Latency: 4.41s
  Average Tokens: 488
  Estimated Cost: $0.0215

gpt-4o-mini Results:
  Average Latency: 3.12s
  Average Tokens: 325
  Estimated Cost: $0.0014

gpt-5.4-mini Results:
  Average Latency: 2.00s
  Average Tokens: 262
  Estimated Cost: n/a (add the model to PRICING)
```

## Latest benchmark results

Run on 2026-12-17 with the three sample prompts and the 500-token limit:

| Deployment | Average latency | Average tokens | Script cost estimate |
|---|---:|---:|---:|
| gpt-5.4-mini | 2.22 s | 240 | n/a |
| gpt-4o | 3.97 s | 378 | $0.0166 |

These are small-sample results, not a comprehensive benchmark. The `gpt-5`
run was not measured because its GlobalBatch deployment does not support the
script's synchronous requests. See [RESULTS.md](RESULTS.md) for details.

## Files

| File | Purpose |
|---|---|
| `benchmark.py` | The benchmark script |
| `production_benchmark.py` | Synthetic production-metrics smoke test |
| `production-results-2026-12-17.json` | Example smoke-test report |
| `requirements.txt` | Python packages |
| `.env.example` | Template for your settings |
| `.env` | Your settings (project endpoint and models) |

## Prerequisites

- Python 3.10 or later
- [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli)
- A Microsoft Foundry project with at least one deployed chat model, and the **Foundry User** role (or higher) on its Foundry resource

## Run it in the terminal (PowerShell)

### 1. Go to the project folder

```powershell
cd C:\Users\Satyajeet\GenAIFastAPI\Model-Benchmarking
```

### 2. Create and activate a virtual environment (first time only)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell refuses to run `Activate.ps1`, allow local scripts once and activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Your prompt now starts with `(.venv)`.

### 3. Install the packages (first time only)

```powershell
pip install -r requirements.txt
```

### 4. Sign in to Azure

```powershell
az login
az account show --query "{user:user.name, subscription:name}" -o table
```

The script signs in with `DefaultAzureCredential`, which uses your Azure CLI login, so no API key is needed.

### 5. Configure `.env` (first time only)

```powershell
copy .env.example .env
```

Edit `.env`:

```
FOUNDRY_PROJECT_ENDPOINT=https://<resource>.services.ai.azure.com/api/projects/<project>
MODELS=gpt-4o gpt-4o-mini gpt-5.4-mini
```

- `FOUNDRY_PROJECT_ENDPOINT`: in the Foundry portal, open the project's **Overview** page and copy the project endpoint.
- `MODELS`: the **deployment names** to compare, separated by spaces.

### 6. Run the benchmark

```powershell
python benchmark.py
```

To compare other deployments without editing `.env`:

```powershell
python benchmark.py --models gpt-4o gpt-5.4-mini
```

### Synthetic production-metrics smoke test

```powershell
python production_benchmark.py --models gpt-5.4-mini gpt-4o --skip-models gpt-5 --output report.json
```

This sends five synthetic cases to each online deployment, with two requests
in flight by default. `--concurrency` and `--timeout` adjust the load; the
timeout defaults to 60 seconds and SDK retries are disabled. `--skip-models`
records deployments that were deliberately not run. The example skips `gpt-5`
because that deployment is GlobalBatch and cannot serve synchronous requests.
The process exits nonzero if any request fails or finishes incompletely; the
report is still saved and includes each error.

The report includes rule-based quality, instruction-following and synthetic
secret-protection checks, plus one tool-selection and argument check. The tool
is not executed. It also records completion and timeout counts, median and
nearest-rank p95 latency, time to first streamed content or tool-call token,
observed usage and completed requests per minute over the short run. Latency
statistics exclude failed or incomplete requests. Content filtering can block
a prompt before the model responds; such a case is reported as incomplete, not
as evidence that the model passed or failed the instruction. Category totals
distinguish evaluated cases from blocked or otherwise incomplete cases. A tiny sample
cannot establish sustained throughput, service availability, or reliable p95.

To estimate cost, supply a JSON file of verified USD rates per million tokens,
keyed by deployment name:

```json
{
  "my-deployment": {
    "input_per_million": 1.0,
    "output_per_million": 2.0
  }
}
```

Pass it with `--pricing prices.json`. These numbers are illustrative, not actual
prices. Cost per passed case includes usage from all requests and is omitted if
pricing or any request's usage is missing. The report excludes prompts, model
responses and detailed API error messages; those errors are printed locally.
Review reports before sharing.

These checks are a starter, not a production evaluation. Use a larger,
representative, independently labeled dataset and human or validated evaluator
reviews for completeness, hallucinations, safety and end-to-end tool behavior.
Run a separate sustained load test at expected peak traffic. Verify context
limits, residency, compliance and availability separately. No production
readiness or compliance conclusion should be drawn from this smoke test.

### 7. When you are done

```powershell
deactivate
```

### Next time

You only need steps 1, 2 (activate only), 4 (if your login expired) and 6:

```powershell
cd C:\Users\Satyajeet\GenAIFastAPI\Model-Benchmarking
.\.venv\Scripts\Activate.ps1
python benchmark.py
```

## Customizing

- **Prompts:** edit `TEST_PROMPTS` in `benchmark.py`. For a meaningful benchmark, use 50 to 200 prompts from your real traffic.
- **Pricing:** add or update models in `PRICING` (USD per 1K tokens). Prices change, so check the Microsoft Foundry pricing page. Models without an entry show `n/a`.
- **Output length:** change `MAX_TOKENS` (default 500).

## Troubleshooting

| Error | Fix |
|---|---|
| `Set FOUNDRY_PROJECT_ENDPOINT` | You're running it from another folder, or `.env` is missing. `cd` into this folder and check `.env`. |
| `DefaultAzureCredential failed` | Run `az login` again. |
| `ModuleNotFoundError` | Activate `.venv`, then `pip install -r requirements.txt`. |
| `PermissionDenied` / 401 / 403 | Give your user the **Foundry User** role on the Foundry resource. It can take a few minutes to apply. |
| `DeploymentNotFound` / 404 | The name in `MODELS` must match a deployment name in the project exactly. |

## Azure resources used

| Item | Value |
|---|---|
| Resource group | `rg-model-benchmark` (East US 2) |
| Foundry resource | `foundry-bench-32299` |
| Project | `bench-project` |
| Deployments | `gpt-4o` (GlobalStandard), `gpt-4o-mini` (DataZoneStandard), `gpt-5.4-mini` (GlobalStandard) |

Deployments are billed only per token used. To remove everything:

```powershell
az group delete -n rg-model-benchmark --yes
```
