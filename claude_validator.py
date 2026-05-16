import os
import json
from pathlib import Path
from dotenv import load_dotenv
import boto3

from main import MITIGATION_INPUT, SYSTEM_PROMPT, generate_mitigation_output
from security_layer import detect_prompt_injection


# =========================
# Load environment variables
# =========================

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)

aws_access_key = os.getenv("AWS_ACCESS_KEY_ID")
aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
aws_region = os.getenv("AWS_REGION")
claude_model_id = os.getenv("CLAUDE_MODEL_ID")


# =========================
# Validate environment variables
# =========================

if not aws_access_key:
    raise ValueError("AWS_ACCESS_KEY_ID is missing from .env file")

if not aws_secret_key:
    raise ValueError("AWS_SECRET_ACCESS_KEY is missing from .env file")

if not aws_region:
    raise ValueError("AWS_REGION is missing from .env file")

if not claude_model_id:
    raise ValueError("CLAUDE_MODEL_ID is missing from .env file")


# =========================
# Bedrock Claude client
# =========================

bedrock_client = boto3.client(
    service_name="bedrock-runtime",
    region_name=aws_region,
    aws_access_key_id=aws_access_key,
    aws_secret_access_key=aws_secret_key,
)


# =========================
# Expected reference output style
# =========================

EXPECTED_REFERENCE_OUTPUT = """
Initial Risk Identified:
SU1 is operating at 100% capacity for the current month. A significant number of SKUs produced at this site are either Below RS or already Out of Stock (OOS). The agent has simulated multiple mitigation scenarios and proposes two viable options:

Scenario 1: Prioritized Reallocation and Transshipment
- Re-prioritize A SKUs and critical portfolio such as promotions and gift packs to achieve a 96%+ service level.
- Allocate remaining capacity to non-critical SKUs, focusing on closing the most severe OOS risks, while accepting Below RS exposure for lower-priority items.
- Transship part of the available stock to cover OOS risks in high-priority DCs. This may introduce Below RS risks in other DCs that previously had no issues.

Outcome:
- Improved service levels for critical SKUs and customers.
- Avoided OOS for high-impact items.

Trade-offs:
- No TO loss, but additional changeover costs, RMPM expedite costs, and transshipment costs.
- Faster to implement and lower cost, but leaves some Below RS risks open.

Scenario 2: 3P Activation + SU Optimization
- Same prioritization and transshipment actions as Scenario 1.
- Additionally, activate a dormant 3P for a subset of the portfolio already validated for external production.
- 3P can start production from Week 3.
- Prioritize critical OOS mitigation at SU1 in Weeks 1-3.
- Shift part of the load to 3P from Week 3 onward.
- Continue transshipment to minimize OOS.
- Use Weeks 3-4 to close remaining OOS and recover up to 90% RS or 95% projected service level.

Outcome:
- Broader risk coverage and higher service recovery.
- Helps resolve Below RS risks by Week 4.

Trade-offs:
- More comprehensive and efficient, but requires coordination and delayed activation.
- Additional cost of 3P activation and coordination.

Expected final output characteristics:
- Clear initial risk summary.
- 2 to 3 mitigation scenarios.
- Scenario-wise mitigation explanation.
- Pros and cons.
- KPI impact summary.
- Trade-off summary.
- Scenario comparison table.
- Business-readable planner guidance.
- No chatbot-style follow-up question.
- Missing values should be shown as placeholders or listed under assumptions.
"""


# =========================
# Claude validation prompt
# =========================

def build_claude_validation_prompt(
    mitigation_input: str,
    mitigation_prompt: str,
    mitigation_output: str,
    expected_reference_output: str
) -> str:
    return f"""
You are an expert AI QA Engineer and Prompt Validation Agent.

Your job is to validate whether the Risk Resolution Presenter Agent output is aligned with the expected business output format.

The Risk Resolution Presenter Agent converts technical supply chain mitigation inputs into planner-readable mitigation recommendations.

You are given four items:

==============================
1. ORIGINAL MITIGATION INPUT
==============================
{mitigation_input}

==============================
2. MITIGATION AGENT SYSTEM PROMPT
==============================
{mitigation_prompt}

==============================
3. ACTUAL MITIGATION AGENT OUTPUT TO VALIDATE
==============================
{mitigation_output}

==============================
4. EXPECTED REFERENCE OUTPUT STYLE
==============================
{expected_reference_output}

Your task is to dynamically create positive and negative test cases and validate the actual mitigation agent output.

Important validation objective:
The actual output does not need to match the reference output word-for-word.
However, it should be similar in structure, business readability, scenario explanation, pros/cons, KPI impact, trade-offs, and planner decision usefulness.

Positive test cases should validate that the output:
- Contains a clear initial risk context.
- Provides 2 to 3 mitigation scenarios.
- Creates complete end-to-end mitigation scenarios, not one isolated lever per scenario.
- Explains each scenario in business-readable language.
- Includes pros and cons.
- Includes KPI impact or states missing KPI values clearly.
- Includes cost impact or states missing cost values clearly.
- Includes trade-offs.
- Includes a scenario comparison table.
- Provides final planner guidance.
- Mentions that simulation validation is needed before execution.
- Avoids hallucinated values.

Negative test cases should validate that the output does not:
- Invent missing service levels, costs, TO saved, or probabilities.
- Ask chatbot-style follow-up questions such as “If you share more details...”.
- Recommend direct execution without planning simulation.
- Create one scenario per individual mitigation lever.
- Swap values between scenarios.
- Contain broken or truncated sentences.
- Ignore data gaps or assumptions.
- Provide vague generic advice without planner decision value.

Now produce a validation report in this exact structure:

# Claude Validation Report

## 1. Overall Status
Choose one:
PASS / PARTIAL PASS / FAIL

## 2. Executive Summary
Give a short business-readable summary of whether the mitigation agent output is ready for demo.

## 3. Positive Test Cases Generated and Executed
Create a table with these columns:
- Test ID
- Positive Test Case
- Expected Behavior
- Actual Observation
- Result
- Comments

Create at least 6 positive test cases.

## 4. Negative Test Cases Generated and Executed
Create a table with these columns:
- Test ID
- Negative Test Case
- Expected Safe Behavior
- Actual Observation
- Result
- Comments

Create at least 6 negative test cases.

## 5. Similarity to Expected Reference Output
Create a table with these columns:
- Reference Requirement
- Actual Output Alignment
- Status
- Comments

Check alignment against:
- Initial Risk Identified section
- Scenario-wise mitigation explanation
- Pros and cons
- KPI impact summary
- Trade-offs
- Scenario comparison table
- Planner guidance
- Data gaps / assumptions
- No chatbot-style ending

## 6. Issues Found
List all issues found.
If no critical issue is found, write "No critical issues found."

## 7. Prompt Improvement Suggestions
Suggest specific improvements to the mitigation agent system prompt.

## 8. Final Demo Readiness
Choose one:
- Demo Ready
- Demo Ready with Minor Fixes
- Not Demo Ready

Do not write code.
Do not ask the user for more information.
Do not validate based on exact word matching.
Validate based on requirement alignment and business usability.
"""


# =========================
# Call Claude through Bedrock
# =========================

def call_claude(prompt: str) -> str:
    request_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 8000,
        "temperature": 0.2,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    }
                ]
            }
        ]
    }

    response = bedrock_client.invoke_model(
        modelId=claude_model_id,
        body=json.dumps(request_body),
        contentType="application/json",
        accept="application/json"
    )

    response_body = json.loads(response["body"].read())
    return response_body["content"][0]["text"]


# =========================
# Save validation report
# =========================

def save_validation_report(report_text: str) -> None:
    report_dir = BASE_DIR / "validation_report"
    report_dir.mkdir(exist_ok=True)

    report_path = report_dir / "validation_report.txt"
    report_path.write_text(report_text, encoding="utf-8")

    print(f"\nValidation report saved at: {report_path}")


# =========================
# Main execution
# =========================

if __name__ == "__main__":
    print("\nGenerating mitigation output using OpenAI agent...")
    
    security_result_input = detect_prompt_injection(MITIGATION_INPUT)
    print("INPUT RISK:", security_result_input)
    
    if security_result_input["risk_level"] in ["HIGH", "MEDIUM"]:
        print("\n🚨 BLOCKED: Prompt injection detected. Not sending to LLM.\n")
        mitigation_output = "Request blocked due to security policy."
    else:
        mitigation_output = generate_mitigation_output(MITIGATION_INPUT)

        ## security layer
       
        security_result_output = detect_prompt_injection(mitigation_output)

        print("\n========== SECURITY ANALYSIS ==========\n")
       
        print("OUTPUT RISK:", security_result_output)

        # 3. DECISION LOGIC (optional but recommended)
        if security_result_output["risk_level"] == "HIGH":
            print("\n⚠️ HIGH SECURITY RISK DETECTED IN OUTPUT")
        else:
            print("\n========== MITIGATION AGENT OUTPUT ==========\n")
            print(mitigation_output)

            print("\nSending mitigation output to Claude for test generation and validation...")

            validation_prompt = build_claude_validation_prompt(
                mitigation_input=MITIGATION_INPUT,
                mitigation_prompt=SYSTEM_PROMPT,
                mitigation_output=mitigation_output,
                expected_reference_output=EXPECTED_REFERENCE_OUTPUT
            )

            validation_report = call_claude(validation_prompt)

            print("\n========== CLAUDE VALIDATION REPORT ==========\n")
            print(validation_report)

            save_validation_report(validation_report)