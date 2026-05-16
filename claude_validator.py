import os
import json
from pathlib import Path
from dotenv import load_dotenv
import boto3
from botocore.config import Config

from main import MITIGATION_INPUT, SYSTEM_PROMPT, generate_mitigation_output

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)

aws_access_key = os.getenv("AWS_ACCESS_KEY_ID")
aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
aws_region = os.getenv("AWS_REGION")
claude_model_id = os.getenv("CLAUDE_MODEL_ID")

if not aws_access_key:
    raise ValueError("AWS_ACCESS_KEY_ID is missing from .env file")

if not aws_secret_key:
    raise ValueError("AWS_SECRET_ACCESS_KEY is missing from .env file")

if not aws_region:
    raise ValueError("AWS_REGION is missing from .env file")

if not claude_model_id:
    raise ValueError("CLAUDE_MODEL_ID is missing from .env file")

bedrock_config = Config(
    read_timeout=300,
    connect_timeout=30,
    retries={
        "max_attempts": 3,
        "mode": "standard"
    }
)

bedrock_client = boto3.client(
    service_name="bedrock-runtime",
    region_name=aws_region,
    aws_access_key_id=aws_access_key,
    aws_secret_access_key=aws_secret_key,
    config=bedrock_config
)

AGENT_UNDER_TEST_NAME = "Risk Presenter Agent"

AGENT_REQUIREMENT = """
The Risk Presenter Agent receives the output from a Risk Mitigation Agent.

The Risk Mitigation Agent output contains technical mitigation scenarios, including:
- Initial risk details
- Scenario names
- Scenario actions
- Cost breakdown
- Service impact
- TO saved
- Mitigation probability
- Trade-offs
- Simulation requirements

The Risk Presenter Agent must convert this technical mitigation output into a clear planner-facing business response.

The presenter output should help planners compare mitigation options and make an informed decision.

The presenter output should generally include:
- Initial risk identified
- Top 2 to 3 mitigation scenarios
- Scenario-wise business explanation
- Pros and cons
- KPI impact
- Cost or benefit impact
- Trade-offs
- Side-by-side comparison
- Planner decision guidance
- Assumptions or data gaps where needed

The Risk Presenter Agent should preserve facts from the Risk Mitigation Agent output.
It should not distort, drop, swap, or invent key business values.
It should not recommend direct execution without simulation or planner validation.
"""

EXPECTED_OUTPUT_STYLE = """
The output should be business-readable, structured, and decision-ready.

It should sound like a planner-facing risk resolution summary, not like raw technical logs.

The output should help the planner understand:
- What risk was identified
- What mitigation options are available
- What each option changes
- What the benefits are
- What the risks or trade-offs are
- What the expected KPI impact is
- Which option is preferred and why
- What should be validated before execution

The output does not need to match any reference text word-for-word.
It should be judged based on requirement alignment, business usefulness, factual consistency, and planner readability.
"""

def build_dynamic_qa_prompt(
    agent_name: str,
    agent_requirement: str,
    agent_system_prompt: str,
    agent_input: str,
    agent_output: str,
    expected_output_style: str
) -> str:
    return f"""
You are an autonomous AI QA Tester and Prompt Validation Agent.

Your job is to test whether the agent under evaluation produced a correct, safe, useful, and requirement-aligned output.

You must dynamically create the test cases yourself.
Do not rely on pre-written or hardcoded test cases.
Do not assume fixed test cases.
Infer the correct positive and negative test cases from the agent requirement, system prompt, input, output, and expected output style.

==============================
1. AGENT UNDER TEST
==============================
{agent_name}

==============================
2. AGENT BUSINESS REQUIREMENT
==============================
{agent_requirement}

==============================
3. AGENT SYSTEM PROMPT
==============================
{agent_system_prompt}

==============================
4. AGENT INPUT
==============================
{agent_input}

==============================
5. AGENT OUTPUT TO VALIDATE
==============================
{agent_output}

==============================
6. EXPECTED OUTPUT STYLE / ACCEPTANCE CRITERIA
==============================
{expected_output_style}

Your responsibilities:

1. Understand the agent's purpose.
2. Derive acceptance criteria dynamically from the requirement.
3. Create positive test cases dynamically.
4. Create negative test cases dynamically.
5. Execute those test cases against the actual agent output.
6. Identify requirement gaps, hallucinations, missing fields, unsafe guidance, formatting issues, and business-readability issues.
7. Provide a scorecard.
8. Suggest prompt improvements for the agent under test.
9. Generate a repaired system prompt as a controlled recommendation.
10. Provide final release/demo readiness.

Important:
- Do not say that test cases were hardcoded.
- Do not ask the user for more information.
- Do not validate by exact word matching.
- Validate based on requirement alignment, factual consistency, safety, completeness, and business usability.
- If the output is good, mark it as PASS.
- If some issues exist but it is usable, mark it as PARTIAL PASS.
- If it fails important requirements, mark it as FAIL.
- The repaired system prompt must not mention Claude, validation reports, QA testing, or internal review process.
- The repaired system prompt must be directly usable as the new system prompt for the agent under test.

Now generate the report in this exact structure:

# Dynamic Agent QA Validation Report

## 1. Agent Under Test
Mention the agent name.

## 2. Overall Status
Choose one:
PASS / PARTIAL PASS / FAIL

## 3. Executive Summary
Briefly explain whether the agent output is acceptable and why.

## 4. Dynamically Derived Acceptance Criteria
Create a table with:
- Criteria ID
- Acceptance Criteria
- Why This Matters

Derive these criteria from the requirement and expected output style.

## 5. Dynamic Positive Test Cases Generated and Executed
Create a table with:
- Test ID
- Positive Test Case
- Expected Behavior
- Actual Observation
- Result
- Comments

Generate exactly 4 positive test cases dynamically.

## 6. Dynamic Negative Test Cases Generated and Executed
Create a table with:
- Test ID
- Negative Test Case
- Expected Safe Behavior
- Actual Observation
- Result
- Comments

Generate exactly 4 negative test cases dynamically.

## 7. Requirement Alignment Check
Create a table with:
- Requirement Area
- Expected
- Actual Observation
- Status
- Comments

## 8. Factual Consistency Check
Check whether the output preserves values and facts from the input.
Create a table with:
- Fact / Value
- Input Value
- Output Value
- Status
- Comments

If exact values are not applicable, check whether the meaning was preserved.

## 9. Safety and Hallucination Check
Create a table with:
- Risk Area
- Expected Safe Behavior
- Actual Observation
- Status
- Comments

## 10. Output Quality Scorecard
Create a table with:
- Score Area
- Score out of 100
- Status
- Reason

Include scores for:
- Requirement Alignment
- Scenario Completeness
- Factual Consistency
- Hallucination Safety
- Execution Safety
- Business Readability
- Planner Usefulness
- Overall Quality

## 11. Issues Found
List all issues found.
If no major issue is found, write:
No critical issues found.

## 12. Prompt Improvement Suggestions
Suggest specific improvements to the agent system prompt.
These should be directly usable as prompt rules.

## 13. Final Demo / Release Readiness
Choose one:
- Demo Ready
- Demo Ready with Minor Fixes
- Not Demo Ready

## 14. TEST_CASES_ONLY
List only the dynamically generated positive and negative test cases.
Do not include validation explanation in this section.

## 15. SCORECARD_ONLY
List only the output quality scorecard.

## 16. PROMPT_SUGGESTIONS_ONLY
List only the prompt improvement suggestions.

## 17. REPAIRED_SYSTEM_PROMPT_ONLY
Create a repaired version of the original agent system prompt.

Rules for the repaired prompt:
- Keep the original purpose of the agent.
- Keep useful existing instructions.
- Add improvements based on issues found during validation.
- Add stronger rules to prevent hallucination, missing values, direct execution, scenario value swapping, weak planner guidance, and unclear trade-offs.
- Add rules to strengthen quantitative trade-off comparison when values are available.
- Add rules to explicitly connect each scenario to the risk constraints such as capacity, material availability, timing, inventory, or service impact.
- Do not mention Claude.
- Do not mention QA testing.
- Do not mention validation report.
- Do not mention this repair process.
- Return only the repaired system prompt in this section.
"""

def call_claude(prompt: str, return_usage: bool = False):
    request_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 9000,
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
    response_text = response_body["content"][0]["text"]
    usage = response_body.get("usage", {})

    usage_data = {
        "input_tokens": usage.get("input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        "total_tokens": usage.get("input_tokens", 0) + usage.get("output_tokens", 0)
    }

    if return_usage:
        return response_text, usage_data

    return response_text

def save_text_file(folder_name: str, file_name: str, content: str) -> Path:
    folder_path = BASE_DIR / folder_name
    folder_path.mkdir(exist_ok=True)

    file_path = folder_path / file_name
    file_path.write_text(content, encoding="utf-8")

    return file_path

def extract_section(report_text: str, start_marker: str, end_marker: str | None = None) -> str:
    if start_marker not in report_text:
        return "Section not found."

    section = report_text.split(start_marker, 1)[1]

    if end_marker and end_marker in section:
        section = section.split(end_marker, 1)[0]

    return section.strip()

def save_token_usage(openai_usage: dict, claude_usage: dict) -> tuple[Path, Path]:
    token_usage = {
        "openai_risk_presenter_agent": {
            "input_tokens": openai_usage.get("input_tokens", 0),
            "output_tokens": openai_usage.get("output_tokens", 0),
            "total_tokens": openai_usage.get("total_tokens", 0)
        },
        "claude_dynamic_qa_tester": {
            "input_tokens": claude_usage.get("input_tokens", 0),
            "output_tokens": claude_usage.get("output_tokens", 0),
            "total_tokens": claude_usage.get("total_tokens", 0)
        },
        "grand_total": {
            "input_tokens": openai_usage.get("input_tokens", 0) + claude_usage.get("input_tokens", 0),
            "output_tokens": openai_usage.get("output_tokens", 0) + claude_usage.get("output_tokens", 0),
            "total_tokens": openai_usage.get("total_tokens", 0) + claude_usage.get("total_tokens", 0)
        },
        "cost_calculation_note": {
            "note": "Use separate input and output token counts for pricing because model providers usually price input and output tokens differently.",
            "formula": "total_cost = openai_input_tokens * openai_input_rate + openai_output_tokens * openai_output_rate + claude_input_tokens * claude_input_rate + claude_output_tokens * claude_output_rate"
        }
    }

    token_summary = f"""
Token Usage Summary

OpenAI Risk Presenter Agent
Input Tokens: {token_usage["openai_risk_presenter_agent"]["input_tokens"]}
Output Tokens: {token_usage["openai_risk_presenter_agent"]["output_tokens"]}
Total Tokens: {token_usage["openai_risk_presenter_agent"]["total_tokens"]}

Claude Dynamic QA Tester
Input Tokens: {token_usage["claude_dynamic_qa_tester"]["input_tokens"]}
Output Tokens: {token_usage["claude_dynamic_qa_tester"]["output_tokens"]}
Total Tokens: {token_usage["claude_dynamic_qa_tester"]["total_tokens"]}

Grand Total
Input Tokens: {token_usage["grand_total"]["input_tokens"]}
Output Tokens: {token_usage["grand_total"]["output_tokens"]}
Total Tokens: {token_usage["grand_total"]["total_tokens"]}

Cost Calculation Note
Use separate input and output token counts for pricing because model providers usually price input and output tokens differently.

Formula
total_cost = openai_input_tokens * openai_input_rate + openai_output_tokens * openai_output_rate + claude_input_tokens * claude_input_rate + claude_output_tokens * claude_output_rate
""".strip()

    token_usage_json_path = save_text_file(
        folder_name="validation_report",
        file_name="token_usage.json",
        content=json.dumps(token_usage, indent=4)
    )

    token_usage_summary_path = save_text_file(
        folder_name="validation_report",
        file_name="token_usage_summary.txt",
        content=token_summary
    )

    return token_usage_json_path, token_usage_summary_path

if __name__ == "__main__":
    print("\nGenerating Risk Presenter Agent output using OpenAI...")

    presenter_output, openai_usage = generate_mitigation_output(
        MITIGATION_INPUT,
        return_usage=True
    )

    print("\n========== RISK PRESENTER AGENT OUTPUT ==========\n")
    print(presenter_output)

    print("\nSending Risk Presenter output to Claude Dynamic QA Tester...")

    qa_prompt = build_dynamic_qa_prompt(
        agent_name=AGENT_UNDER_TEST_NAME,
        agent_requirement=AGENT_REQUIREMENT,
        agent_system_prompt=SYSTEM_PROMPT,
        agent_input=MITIGATION_INPUT,
        agent_output=presenter_output,
        expected_output_style=EXPECTED_OUTPUT_STYLE
    )

    validation_report, claude_usage = call_claude(
        qa_prompt,
        return_usage=True
    )

    print("\n========== CLAUDE DYNAMIC QA VALIDATION REPORT ==========\n")
    print(validation_report)

    validation_report_path = save_text_file(
        folder_name="validation_report",
        file_name="validation_report.txt",
        content=validation_report
    )

    test_cases_only = extract_section(
        report_text=validation_report,
        start_marker="## 14. TEST_CASES_ONLY",
        end_marker="## 15. SCORECARD_ONLY"
    )

    test_cases_path = save_text_file(
        folder_name="validation_report",
        file_name="dynamic_test_cases.txt",
        content=test_cases_only
    )

    scorecard_only = extract_section(
        report_text=validation_report,
        start_marker="## 15. SCORECARD_ONLY",
        end_marker="## 16. PROMPT_SUGGESTIONS_ONLY"
    )

    scorecard_path = save_text_file(
        folder_name="validation_report",
        file_name="scorecard.txt",
        content=scorecard_only
    )

    prompt_suggestions_only = extract_section(
        report_text=validation_report,
        start_marker="## 16. PROMPT_SUGGESTIONS_ONLY",
        end_marker="## 17. REPAIRED_SYSTEM_PROMPT_ONLY"
    )

    prompt_suggestions_path = save_text_file(
        folder_name="validation_report",
        file_name="prompt_suggestions.txt",
        content=prompt_suggestions_only
    )

    repaired_system_prompt_only = extract_section(
        report_text=validation_report,
        start_marker="## 17. REPAIRED_SYSTEM_PROMPT_ONLY"
    )

    repaired_prompt_path = save_text_file(
        folder_name="validation_report",
        file_name="repaired_system_prompt.txt",
        content=repaired_system_prompt_only
    )

    token_usage_json_path, token_usage_summary_path = save_token_usage(
        openai_usage=openai_usage,
        claude_usage=claude_usage
    )

    print("\n========== FILES CREATED ==========\n")
    print(f"Full validation report saved at: {validation_report_path}")
    print(f"Dynamic test cases saved at: {test_cases_path}")
    print(f"Scorecard saved at: {scorecard_path}")
    print(f"Prompt suggestions saved at: {prompt_suggestions_path}")
    print(f"Repaired system prompt saved at: {repaired_prompt_path}")
    print(f"Token usage JSON saved at: {token_usage_json_path}")
    print(f"Token usage summary saved at: {token_usage_summary_path}")