"""Benchmark deployed Microsoft Foundry models on latency, token usage and cost.

Based on the Chapter 4 "Exploring Model Catalog and Evaluation" sample, updated
for azure-ai-projects 2.x (the book's get_chat_completions_client() no longer
exists; the project now hands out an authenticated OpenAI client instead).

Usage:
    az login
    set FOUNDRY_PROJECT_ENDPOINT=https://<resource>.services.ai.azure.com/api/projects/<project>
    python benchmark.py --models gpt-4o gpt-4o-mini
"""

import argparse
import os
import time

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# Price in USD per 1K tokens. Pricing changes frequently -- always verify against
# the Microsoft Foundry pricing page before using these numbers for budget planning.
# Values for gpt-4o / gpt-4o-mini are the ones printed in the book.
PRICING = {
    "gpt-4o": {"input": 0.005, "output": 0.015},
    "gpt-4o-mini": {"input": 0.0005, "output": 0.0015},
}

# In production, replace these with a representative slice of your actual
# traffic -- typically 50 to 200 prompts covering the full range of tasks and
# input lengths the model will see.
TEST_PROMPTS = [
    "Explain quantum computing in simple terms.",
    "Write a Python function to calculate Fibonacci numbers.",
    "Summarize the key benefits of cloud computing.",
]

MAX_TOKENS = 500


def get_client():
    """Initialize the Foundry project and return an authenticated OpenAI client."""
    endpoint = os.environ.get("FOUNDRY_PROJECT_ENDPOINT")
    if not endpoint:
        raise SystemExit(
            "Set FOUNDRY_PROJECT_ENDPOINT, e.g. "
            "https://<resource>.services.ai.azure.com/api/projects/<project>"
        )
    project = AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential())
    return project.get_openai_client()


def calculate_cost(model_name, prompt_tokens, completion_tokens):
    """Estimate cost from token usage.

    The book averages the input and output price over total tokens; here input
    and output tokens are priced separately, which is what you are billed for.
    Returns None when the model has no entry in PRICING.
    """
    price = PRICING.get(model_name)
    if price is None:
        return None
    return (sum(prompt_tokens) / 1000) * price["input"] + (
        sum(completion_tokens) / 1000
    ) * price["output"]


def benchmark_model(client, model_name, test_prompts):
    """Benchmark a model (deployment name) with test prompts."""
    latencies = []
    token_counts = []
    prompt_tokens = []
    completion_tokens = []

    for prompt in test_prompts:
        start_time = time.time()
        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            # max_completion_tokens replaces max_tokens and is required by
            # reasoning models (gpt-5, o-series); older models accept it too.
            max_completion_tokens=MAX_TOKENS,
        )
        latency = time.time() - start_time
        latencies.append(latency)
        prompt_tokens.append(response.usage.prompt_tokens)
        completion_tokens.append(response.usage.completion_tokens)
        token_counts.append(
            response.usage.prompt_tokens + response.usage.completion_tokens
        )

    return {
        "model": model_name,
        "avg_latency": sum(latencies) / len(latencies),
        "avg_tokens": sum(token_counts) / len(token_counts),
        "total_cost_estimate": calculate_cost(
            model_name, prompt_tokens, completion_tokens
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--models",
        nargs="+",
        default=os.environ.get("MODELS", "gpt-4o gpt-4o-mini").split(),
        help="Deployment names to compare (default: gpt-4o gpt-4o-mini)",
    )
    args = parser.parse_args()

    client = get_client()

    # Compare multiple models
    results = []
    for model in args.models:
        try:
            result = benchmark_model(client, model, TEST_PROMPTS)
        except Exception as exc:  # keep going if one deployment is missing
            print(f"\n{model} failed: {exc}")
            continue
        results.append(result)
        cost = result["total_cost_estimate"]
        print(f"\n{model} Results:")
        print(f"  Average Latency: {result['avg_latency']:.2f}s")
        print(f"  Average Tokens: {result['avg_tokens']:.0f}")
        print(
            f"  Estimated Cost: ${cost:.4f}"
            if cost is not None
            else "  Estimated Cost: n/a (add the model to PRICING)"
        )

    return results


if __name__ == "__main__":
    main()
