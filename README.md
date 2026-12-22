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

## Use Groq for generation and grading

1. Create a [Groq API key](https://console.groq.com/keys). One key covers both models.
2. In the same directory as `pyproject.toml`, open or create `.env`. Put the key immediately after `GROQ_API_KEY=` on a single line. Keep the real key out of `.env.example` and Git.
3. Restart the server. With Docker Compose, run `docker compose up -d --build` to reload the environment.
4. Open **Settings â†’ Model providers**. Check that Groq is configured, then try a short prompt in **Playground**. Choose **Evaluate** on the answer to test the judge.

| Role | Default model | How it runs |
| --- | --- | --- |
| Generate an answer | `qwen/qwen3.8-27b` | Instruct mode in Playground and Model Comparison |
| Grade an answer | `openai/gpt-oss-120b` | Low reasoning effort and JSON output in Evaluation Lab and Model Comparison |

The `openai/` prefix is part of the model ID. Both calls use Groq. No OpenAI or Anthropic key is required.

A cloud judge receives the question, response, reference, instructions and source text. Choose **Local models** for offline grading or set `EVALTRELLIS_GROQ_DEFAULT_JUDGE=false` to make local grading the web default. Without a Groq key, Groq is disabled. API requests use local grading unless you set [the evaluator field](API_DOCUMENTATION.md).

Both models request temperature zero to reduce variation across runs. The Groq output limit defaults to 2,048 tokens per call, including reasoning. Change `EVALTRELLIS_GROQ_MAX_OUTPUT_TOKENS` to adjust it within the global provider limit. Long passages and large comparisons can exhaust [Groq rate limits](https://console.groq.com/docs/rate-limits). Start with one short case.

## Configure and integrate

See [.env.example](.env.example) for optional settings to add to your existing `.env`. Keep credentials out of version control. Provider-backed features can send content to the configured service. Review the [security guide](SECURITY.md) before using sensitive data.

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

## Continuous integration

To verify automatic CI, open [push runs](https://github.com/Ankitkumar1141/evaltrellis/actions?query=event%3Apush) and match the branch and commit to your push. If the Actions page shows a disabled-workflows banner, a repository administrator can enable Actions there. A successful manual run only verifies the workflow itself.

Pushes and pull requests run the checks workflow. To run it manually, open [Actions → checks](https://github.com/Ankitkumar1141/evaltrellis/actions/workflows/ci.yml), choose **Run workflow**, and select `main` or `eval`. You can also run `gh workflow run ci.yml --ref eval` from this repository.

The test job installs the pinned evaluation models and Chromium, checks formatting and types, scans dependencies, and uploads test and coverage XML reports. Unexpected skips fail the job. The suite tracks three expected failures for [a documented offline safety limitation](FAILED_EXAMPLE_INVESTIGATION.md). See the [security notes](SECURITY.md) for the dependency audit policy. The image job builds the Docker image and waits for the application health check. CI does not need live provider keys.

## Maintainer and license

[Ankit kumar](https://github.com/Ankitkumar1141) maintains EvalTrellis. This repository imports and adapts [Sentinel AI at 20de4c3](https://github.com/MohammadAdnan652/sentinel-ai/tree/20de4c36e48ce5bfcef5163f2e6dff08475b34a0), originally credited to Mohammad Adnan, under the [MIT license](LICENSE). The per-file import commits record the migration. The [evidence index](EVIDENCE_INDEX.md) identifies historical reports, screenshots and test output from the upstream release.

The downloaded models have separate licenses. The original BGE model uses MIT and the two cross-encoders use Apache 2.0.
