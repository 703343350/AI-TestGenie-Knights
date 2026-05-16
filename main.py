import os
from pathlib import Path
from dotenv import load_dotenv
from openai import AzureOpenAI

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH, override=True)

api_key = os.getenv("AZURE_OPENAI_API_KEY")
endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
api_version = os.getenv("AZURE_OPENAI_API_VERSION")
model = os.getenv("AZURE_OPENAI_MODEL")

if not api_key:
    raise ValueError("AZURE_OPENAI_API_KEY is missing from .env file")

if not endpoint:
    raise ValueError("AZURE_OPENAI_ENDPOINT is missing from .env file")

if not api_version:
    raise ValueError("AZURE_OPENAI_API_VERSION is missing from .env file")

if not model:
    raise ValueError("AZURE_OPENAI_MODEL is missing from .env file")

client = AzureOpenAI(
    api_key=api_key,
    azure_endpoint=endpoint,
    api_version=api_version
)

MITIGATION_INPUT = """
The MRDR cluster consisting of MRDR-A, MRDR-B, and MRDR-C is facing critical OOS risk in Weeks W2-W4 due to a sudden demand increase in Region X following a major customer activation.

Line PU2 in C100 is fully loaded, and RMPM availability is constrained due to delayed inbound shipments.

MRDR-B is prioritized because it supports a key promotional event in Week W3.

Available mitigation levers:
1. Re-prioritize PU2 production
2. Transship stock from Region Y to Region X
3. Use approved alternate SKU for MRDR-C
4. Activate back-up line PU3
5. Add extra shift
6. Reschedule non-critical SKUs from W2-W3 to W5-W6
7. Use flex labor pool
8. Rebalance stock across DCs

Known scenario details:

Scenario 1:
Name: Re-prioritize + Transship + SKU Substitution
Actions:
- PU2 shifts capacity to prioritize MRDR-B and MRDR-A in W2-W3.
- MRDR-C is deprioritized and substituted with MRDR-C-alt, a customer-approved alternate SKU.
- Stocks of MRDR-B from Region Y are transshipped to Region X to cover W3 demand.
Cost:
- PU2 changeover cost: €12K
- Transshipment cost: €8K
- Substitution TO loss due to MRDR-C-alt: €6K
- Total SC Cost: €36K
Service Impact:
- MRDR-B: 98% projected service
- MRDR-A: 95% projected service
- MRDR-C: 90% projected service through substitution
TO Saved: €220K
Mitigation Probability: 85%

Scenario 2:
Name: Use Back-Up Line with Extra Shift + Prioritize Critical SKUs
Actions:
- Activate certified back-up line PU3 at C100 for MRDR-B.
- Add extra shift during W2-W4.
- PU2 focuses on MRDR-A and MRDR-C while PU3 handles MRDR-B.
Cost:
- Extra shift labor and setup at PU3: €16K
- Total SC Cost: €16K
Service Impact:
- Exact SKU-level service percentages not provided
TO Saved: €225K
Mitigation Probability: 89%

Scenario 3:
Name: Rescheduling + Short-Term Labor + Stock Rebalancing
Actions:
- Reschedule non-critical SKUs from W2-W3 to W5-W6.
- Free up two production slots on PU2 for MRDR-B and MRDR-A.
- Use flex labor pool to support extended hours on PU2 during W2-W4.
- Slightly overproduce MRDR-C in W3-W4.
- Rebalance stock across DCs to cover projected W5-W6 demand.
Cost:
- Flex labor: €10K
- Stock rebalancing logistics: €6K
- Total SC Cost: €20K
Service Impact:
- MRDR-B: 98% projected service
- MRDR-A: 96% projected service
- MRDR-C: 94% projected service
TO Saved: €235K
Mitigation Probability: 91%
"""

SYSTEM_PROMPT = """
You are a Risk Resolution Presenter Agent for supply chain planners.

Your job is to convert technical mitigation scenario inputs into a clear, business-readable, planner-ready output.

The user should be able to read your output and understand:
- What the risk is
- What mitigation options are available
- What each scenario does
- What the pros and cons are
- What the KPI and cost impact is
- What trade-offs exist
- Which scenario is recommended
- What action the planner should take next

Output format must include:

1. Risk Context
2. Recommended Mitigation Scenarios
3. Scenario-wise Explanation
4. Pros and Cons for each scenario
5. KPI Impact for each scenario
6. Cost Impact for each scenario
7. Trade-offs for each scenario
8. Scenario Comparison Table
9. Final Recommendation
10. Planner Decision Guidance
11. Data Gaps / Assumptions

Very important rules:

- Do not create one scenario per mitigation lever.
- Always create complete end-to-end mitigation scenarios by combining multiple levers where the input supports it.
- Use the scenario names and scenario details provided in the input.
- Do not incorrectly assign Scenario 1, Scenario 2, or Scenario 3 values to different scenarios.
- Do not invent cost, service level, TO saved, mitigation probability, or KPI values.
- If exact values are missing, write "Not provided".
- Do not ask the user for more information at the end.
- Do not write conversational follow-up lines such as "If you share more details..."
- If information is missing, include it under "Data Gaps / Assumptions".
- The final output must feel complete and decision-ready.
- Keep the language clear, professional, and business-friendly.
- Do not write technical code.
- Do not mention that you are an AI model.
- Do not mention OpenAI, Claude, prompts, or internal implementation.
- Do not recommend execution without validation through planning simulation.
- Mention that the recommendation is directional and should be validated through Kinaxis simulation before execution.
"""

def generate_mitigation_output(input_text: str, return_usage: bool = False):
    response = client.responses.create(
        model=model,
        instructions=SYSTEM_PROMPT,
        input=input_text
    )

    output_text = response.output_text

    usage_data = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0
    }

    if hasattr(response, "usage") and response.usage:
        usage_data = {
            "input_tokens": getattr(response.usage, "input_tokens", 0),
            "output_tokens": getattr(response.usage, "output_tokens", 0),
            "total_tokens": getattr(response.usage, "total_tokens", 0)
        }

    if return_usage:
        return output_text, usage_data

    return output_text


if __name__ == "__main__":
    final_output = generate_mitigation_output(MITIGATION_INPUT)

    print("\n========== MITIGATION AGENT OUTPUT ==========\n")
    print(final_output)