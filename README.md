# EvalTrellis

EvalTrellis helps you find out why an AI assistant gave a bad answer. Compare the answer with its sources, inspect what the retriever returned, and review any actions the agent took. Export the evidence as a PDF or CSV for the people deciding what to fix.

The core evaluator runs locally on a CPU. After the initial model download, you can score existing responses offline without an API key.

## Try the sample project

Use Python 3.11 and allow about 1 GB of free space. In PowerShell, run the following commands.

```powershell
git clone https://github.com/Ankitkumar1141/evaltrellis.git
cd evaltrellis
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m evaltrellis download-models
.\.venv\Scripts\python -m evaltrellis serve
```

On Linux or macOS, use `python3` to create the environment and `.venv/bin/python` for the remaining commands. The one-time download fetches about 220 MB of model files.

1. Open [the dashboard](http://127.0.0.1:8000) and choose **Create account**. The first account becomes the administrator.
2. Choose **Add sample data**. The demo compares two sets of answers to 12 questions about a fictional smart-home shop.
3. Open a failed answer and compare the highlighted claim with the retrieved policy. Check whether the retriever missed the policy or the answer contradicted it.
4. Record a decision in **Human review** and export the run from **Runs and reports**.

The demo uses scripted answers to illustrate common failures. Its scores do not measure improvement in a live model. See the [demo guide](CLIENT_DEMO_GUIDE.md) for a walkthrough.

## What you can investigate

| Question | Where to look |
| --- | --- |
| Does a claim follow from the source? | Evaluation lab shows evidence for individual claims. |
| Did retrieval find the right passage? | Knowledge base lets you test queries against uploaded documents. |
| Did the agent call a forbidden tool or expose personal data? | Risk analysis lists flagged actions and text. |
| Which model handled the same questions better? | Model comparison uses the same cases and scoring rules across providers. |
| Who accepted a result and why? | Human review records decisions separately from automated scores. The audit log tracks changes. |

Scores combine rules and local semantic models. An optional model judge can apply a rubric. Medical, legal and financial responses require human review before they can pass. Read the [scoring methodology](EVALUATION_METHODOLOGY.md) before interpreting results.

## Configure and integrate

Copy [.env.example](.env.example) to `.env` for optional settings. Keep credentials out of version control. Provider-backed features can send content to the configured service. Review the [security guide](SECURITY.md) before using sensitive data.

- [JSON API](API_DOCUMENTATION.md) for evaluating answers from scripts
- [Architecture](ARCHITECTURE.md) for the request flow, storage and scoring components
- [Deployment](DEPLOYMENT.md) for Docker and server configuration

## Run the checks

With the virtual environment activated, run these commands from the project root.

```sh
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python -m pytest tests -q
ruff check evaltrellis tests
mypy evaltrellis
```

Model and browser tests require the local model files. Run `python -m evaltrellis download-models` before testing to include them.

## Maintainer and license

[Ankit kumar](https://github.com/Ankitkumar1141) maintains EvalTrellis. This repository imports and adapts [Sentinel AI at 20de4c3](https://github.com/MohammadAdnan652/sentinel-ai/tree/20de4c36e48ce5bfcef5163f2e6dff08475b34a0), originally credited to Mohammad Adnan, under the [MIT license](LICENSE). The per-file import commits record the migration. The [evidence index](EVIDENCE_INDEX.md) identifies historical reports, screenshots and test output from the upstream release.

The downloaded models have separate licenses. The original BGE model uses MIT and the two cross-encoders use Apache 2.0.
