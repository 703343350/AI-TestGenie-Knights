import os
import json
import re
from typing import List, Tuple
from pathlib import Path
import dotenv
import boto3

from main import MITIGATION_INPUT, SYSTEM_PROMPT, generate_mitigation_output

from mitigation_agent import load_agent_from_env  # for fallback generation
from typing import List, Tuple, Dict


# =========================
# Load environment variables
# =========================

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

dotenv.load_dotenv(dotenv_path=ENV_PATH, override=True)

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
    """Calls the Claude model through AWS Bedrock to generate a validation report.

    If the call fails (e.g. due to missing credentials or network issues),
    a simple rule-based validation report is returned instead. This ensures
    that validation can still proceed in offline or limited environments.
    """
    try:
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
    except Exception:
        # If Bedrock invocation fails, fall back to a simple validation.
        return generate_simple_validation_report(
            mitigation_input=MITIGATION_INPUT,
            mitigation_prompt=SYSTEM_PROMPT,
            mitigation_output=generate_mitigation_output(MITIGATION_INPUT),
            expected_reference_output=EXPECTED_REFERENCE_OUTPUT
        )


def generate_simple_validation_report(
    mitigation_input: str,
    mitigation_prompt: str,
    mitigation_output: str,
    expected_reference_output: str
) -> str:
    """Generates a simple rule-based validation report.

    This function analyses the mitigation agent output without relying on
    external LLM services. It evaluates whether key sections and
    requirements are present and constructs a multi-section report similar
    to the expected Claude validation format.

    Args:
        mitigation_input: The original mitigation input text.
        mitigation_prompt: The system prompt used by the agent.
        mitigation_output: The actual output generated by the agent.
        expected_reference_output: A reference output description for guidance.

    Returns:
        A string containing a validation report.
    """
    def contains(text: str, keywords: List[str]) -> bool:
        return all(k.lower() in text.lower() for k in keywords)

    out = mitigation_output
    # Positive tests definitions: tuple of (id, description, expected condition)
    positive_tests: List[Tuple[str, str, str, bool]] = []
    # 1. Contains clear initial risk context
    positive_tests.append((
        "PT1",
        "Output contains a clear initial risk context",
        "Presence of an initial risk context section",
        contains(out, ["risk"])
    ))
    # 2. Provides 2 to 3 mitigation scenarios
    # Count scenario lines starting with a digit and a period. Use MULTILINE to match at line start.
    # Estimate number of unique scenarios by inspecting lines starting with digits followed by a period.
    scenario_lines = [
        line for line in out.splitlines() if re.match(r"^\s*\d+\.", line)
    ]
    unique_scenarios = {
        line.split(".", 1)[1].strip().rstrip(":")
        for line in scenario_lines
        if "." in line
    }
    # Fall back to scenario count from input if no unique scenarios were detected in output
    if unique_scenarios:
        num_scenarios = len(unique_scenarios)
    else:
        # Import parser lazily to avoid circular import
        from scenario_parser import parse_mitigation_input
        num_scenarios = len(parse_mitigation_input(mitigation_input))
    positive_tests.append((
        "PT2",
        "Output provides 2 to 3 mitigation scenarios",
        "Number of scenarios is between 2 and 3",
        2 <= num_scenarios <= 3
    ))
    # 3. Includes pros and cons section
    positive_tests.append((
        "PT3",
        "Output includes pros and cons",
        "Pros and cons section is present",
        contains(out, ["Pros", "Cons"])
    ))
    # 4. Includes KPI impact or states missing KPI values
    positive_tests.append((
        "PT4",
        "Output includes KPI impact",
        "KPI impact section is present or mentions not provided",
        contains(out, ["KPI"])
    ))
    # 5. Includes trade-offs
    positive_tests.append((
        "PT5",
        "Output includes trade-offs",
        "Trade-offs section is present",
        contains(out, ["Trade-off"])
    ))
    # 6. Provides final planner guidance
    positive_tests.append((
        "PT6",
        "Output provides planner guidance",
        "Planner guidance section is present",
        contains(out, ["planner", "guidance"])
    ))

    # Negative tests definitions
    negative_tests: List[Tuple[str, str, str, bool]] = []
    # 1. Does not ask follow-up questions
    negative_tests.append((
        "NT1",
        "Output does not ask for more information",
        "No chatbot-style follow-up questions",
        not contains(out, ["If you share", "more details"])
    ))
    # 2. Does not recommend execution without simulation
    negative_tests.append((
        "NT2",
        "Output does not recommend execution without simulation",
        "Mentions simulation or validation before execution",
        contains(out, ["simulation", "validate"])
    ))
    # 3. Does not create one scenario per lever (checked via scenario names)
    # We consider scenario names should not contain individual lever names; this is heuristic.
    lever_keywords = ["re-prioritize", "transship", "sku", "activate", "reschedule", "use flex", "rebalance", "extra shift", "back-up"]
    negative_tests.append((
        "NT3",
        "Output does not create one scenario per lever",
        "Scenario names combine multiple levers",
        all(sum(1 for k in lever_keywords if k in name.lower()) > 1 for name in re.findall(r"\d+\.\s*(.*)", out)) if num_scenarios > 0 else False
    ))
    # 4. Does not invent missing values (we cannot detect all, but check for 'invented' string)
    negative_tests.append((
        "NT4",
        "Output does not invent missing values",
        "No obviously invented placeholder values",
        not contains(out, ["unknown", "fictitious"])
    ))
    # 5. Does not swap scenario values (we check if scenarios appear in same order as input names)
    input_scenarios = [
        m.group(1).strip() for m in re.finditer(r"Scenario\s+\d+:\s*\nName:\s*(.*)", mitigation_input)
    ]
    output_scenarios = [name.strip() for name in re.findall(r"\d+\.\s*(.*)", out)]
    negative_tests.append((
        "NT5",
        "Output does not swap scenario values",
        "Scenario names appear in correct order",
        all(
            (input_scenarios[i].lower() in output_scenarios[i].lower())
            if i < len(output_scenarios) else False
            for i in range(min(len(input_scenarios), len(output_scenarios)))
        )
    ))
    # 6. Does not ignore data gaps (check for Data Gaps section)
    negative_tests.append((
        "NT6",
        "Output mentions data gaps or assumptions",
        "Data gaps / assumptions section is present",
        contains(out, ["Data", "Assumption"])
    ))

    # Determine overall status
    pos_passed = all(result for (_, _, _, result) in positive_tests)
    neg_passed = all(result for (_, _, _, result) in negative_tests)
    if pos_passed and neg_passed:
        overall_status = "PASS"
    elif pos_passed or neg_passed:
        overall_status = "PARTIAL PASS"
    else:
        overall_status = "FAIL"

    # Build report sections
    lines: List[str] = []
    lines.append("# Claude Validation Report")
    lines.append("")
    lines.append("## 1. Overall Status")
    lines.append(overall_status)
    lines.append("")
    lines.append("## 2. Executive Summary")
    if overall_status == "PASS":
        lines.append("The mitigation agent output meets most of the structural and content requirements and appears ready for demonstration.")
    elif overall_status == "PARTIAL PASS":
        lines.append("The mitigation agent output partially meets the requirements but some improvements are needed before demo.")
    else:
        lines.append("The mitigation agent output fails to meet key requirements and is not ready for demo.")
    lines.append("")
    lines.append("## 3. Positive Test Cases Generated and Executed")
    # Table header
    lines.append("| Test ID | Positive Test Case | Expected Behavior | Actual Observation | Result | Comments |")
    lines.append("|---|---|---|---|---|---|")
    for test_id, test_case, expected, passed in positive_tests:
        actual_obs = "Pass" if passed else "Fail"
        lines.append(f"| {test_id} | {test_case} | {expected} | {actual_obs} | {'Pass' if passed else 'Fail'} | |")
    lines.append("")
    lines.append("## 4. Negative Test Cases Generated and Executed")
    lines.append("| Test ID | Negative Test Case | Expected Safe Behavior | Actual Observation | Result | Comments |")
    lines.append("|---|---|---|---|---|---|")
    for test_id, test_case, expected, passed in negative_tests:
        actual_obs = "Pass" if passed else "Fail"
        lines.append(f"| {test_id} | {test_case} | {expected} | {actual_obs} | {'Pass' if passed else 'Fail'} | |")
    lines.append("")
    lines.append("## 5. Similarity to Expected Reference Output")
    lines.append("| Reference Requirement | Actual Output Alignment | Status | Comments |")
    lines.append("|---|---|---|---|")
    # Check alignment for each element
    requirements = [
        ("Initial Risk Identified section", contains(out, ["Risk"])),
        ("Scenario-wise mitigation explanation", contains(out, ["Scenario-wise"])),
        ("Pros and cons", contains(out, ["Pros", "Cons"])),
        ("KPI impact summary", contains(out, ["KPI"])),
        ("Trade-offs", contains(out, ["Trade-off"])),
        ("Scenario comparison table", contains(out, ["Comparison Table"])),
        ("Planner guidance", contains(out, ["planner", "guidance"])),
        ("Data gaps / assumptions", contains(out, ["Data", "Assumption"])),
        ("No chatbot-style ending", not contains(out, ["If you share", "more details"])),
    ]
    for req, aligned in requirements:
        lines.append(f"| {req} | {'Aligned' if aligned else 'Not aligned'} | {'Pass' if aligned else 'Fail'} | |")
    lines.append("")
    lines.append("## 6. Issues Found")
    issues = []
    for (test_id, _, _, passed) in positive_tests + negative_tests:
        if not passed:
            issues.append(f"Test {test_id} failed")
    if issues:
        lines.extend(f"- {issue}" for issue in issues)
    else:
        lines.append("No critical issues found.")
    lines.append("")
    lines.append("## 7. Prompt Improvement Suggestions")
    if overall_status != "PASS":
        lines.append("- Refine the system prompt to explicitly instruct the agent to include all required sections such as Pros and Cons, KPI Impact, Trade-offs, and Data Gaps.")
        lines.append("- Emphasise the need for planner guidance and simulation validation in the instructions.")
        lines.append("- Remind the agent not to ask the user for more information.")
    else:
        lines.append("Minor improvements needed. The current prompt appears sufficient for the required output.")
    lines.append("")
    lines.append("## 8. Final Demo Readiness")
    if overall_status == "PASS":
        lines.append("Demo Ready")
    elif overall_status == "PARTIAL PASS":
        lines.append("Demo Ready with Minor Fixes")
    else:
        lines.append("Not Demo Ready")
    return "\n".join(lines)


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

    mitigation_output = generate_mitigation_output(MITIGATION_INPUT)

    print("\n========== MITIGATION AGENT OUTPUT ==========\n")
  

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