from pathlib import Path
import re
import html


def extract_metric(pattern: str, text: str, default: int = 0) -> int:
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return default
    return int(match.group(1))


def extract_scenario_metrics(input_text: str):
    scenarios = []

    scenario_blocks = re.split(r"\nScenario\s+\d+:\n", input_text)[1:]

    for block in scenario_blocks:
        name_match = re.search(r"Name:\s*(.*)", block)
        name = name_match.group(1).strip() if name_match else "Scenario"

        cost = extract_metric(r"Total SC Cost:\s*€(\d+)K", block)
        to_saved = extract_metric(r"TO Saved:\s*€(\d+)K", block)
        probability = extract_metric(r"Mitigation Probability:\s*(\d+)%", block)

        service_values = [int(x) for x in re.findall(r"(\d+)% projected service", block)]
        avg_service = round(sum(service_values) / len(service_values)) if service_values else 0

        scenarios.append(
            {
                "name": name,
                "cost": cost,
                "to_saved": to_saved,
                "probability": probability,
                "avg_service": avg_service,
            }
        )

    return scenarios


def markdown_to_html(markdown_text: str) -> str:
    lines = markdown_text.splitlines()
    html_lines = []
    in_ul = False
    in_table = False

    for line in lines:
        stripped = line.strip()

        if not stripped:
            if in_ul:
                html_lines.append("</ul>")
                in_ul = False
            if in_table:
                html_lines.append("</table>")
                in_table = False
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [format_inline(c.strip()) for c in stripped.strip("|").split("|")]

            if all(set(c.replace("-", "").strip()) == set() for c in cells):
                continue

            if not in_table:
                html_lines.append("<table>")
                in_table = True
                html_lines.append("<tr>" + "".join(f"<th>{c}</th>" for c in cells) + "</tr>")
            else:
                html_lines.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
            continue

        if in_table:
            html_lines.append("</table>")
            in_table = False

        if stripped.startswith("- "):
            if not in_ul:
                html_lines.append("<ul>")
                in_ul = True
            html_lines.append(f"<li>{format_inline(stripped[2:])}</li>")
            continue

        if in_ul:
            html_lines.append("</ul>")
            in_ul = False

        if stripped.startswith("### "):
            html_lines.append(f"<h3>{format_inline(stripped[4:])}</h3>")
        elif stripped.startswith("## "):
            html_lines.append(f"<h2>{format_inline(stripped[3:])}</h2>")
        elif stripped.startswith("# "):
            html_lines.append(f"<h1>{format_inline(stripped[2:])}</h1>")
        elif stripped == "---":
            html_lines.append("<hr>")
        else:
            html_lines.append(f"<p>{format_inline(stripped)}</p>")

    if in_ul:
        html_lines.append("</ul>")

    if in_table:
        html_lines.append("</table>")

    return "\n".join(html_lines)


def format_inline(text: str) -> str:
    text = html.escape(text)
    text = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*(.*?)\*", r"<em>\1</em>", text)
    return text


def build_bar_chart(title: str, scenarios, metric_key: str, suffix: str):
    max_value = max([s[metric_key] for s in scenarios] + [1])

    bars = ""

    for scenario in scenarios:
        value = scenario[metric_key]
        width = round((value / max_value) * 100)

        bars += f"""
        <div class="bar-row">
            <div class="bar-label">{html.escape(scenario["name"])}</div>
            <div class="bar-track">
                <div class="bar-fill" style="width:{width}%;">
                    {value}{suffix}
                </div>
            </div>
        </div>
        """

    return f"""
    <div class="chart-card">
        <h3>{title}</h3>
        {bars}
    </div>
    """


def build_kpi_cards(scenarios):
    best_to_saved = max(scenarios, key=lambda x: x["to_saved"])
    lowest_cost = min(scenarios, key=lambda x: x["cost"])
    highest_probability = max(scenarios, key=lambda x: x["probability"])

    return f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-title">Best TO Saved</div>
            <div class="kpi-value">€{best_to_saved["to_saved"]}K</div>
            <div class="kpi-subtitle">{html.escape(best_to_saved["name"])}</div>
        </div>

        <div class="kpi-card">
            <div class="kpi-title">Lowest Cost</div>
            <div class="kpi-value">€{lowest_cost["cost"]}K</div>
            <div class="kpi-subtitle">{html.escape(lowest_cost["name"])}</div>
        </div>

        <div class="kpi-card">
            <div class="kpi-title">Highest Probability</div>
            <div class="kpi-value">{highest_probability["probability"]}%</div>
            <div class="kpi-subtitle">{html.escape(highest_probability["name"])}</div>
        </div>
    </div>
    """


def build_metrics_table(scenarios):
    rows = ""

    for scenario in scenarios:
        rows += f"""
        <tr>
            <td>{html.escape(scenario["name"])}</td>
            <td>€{scenario["cost"]}K</td>
            <td>€{scenario["to_saved"]}K</td>
            <td>{scenario["probability"]}%</td>
            <td>{scenario["avg_service"] if scenario["avg_service"] else "Not provided"}</td>
        </tr>
        """

    return f"""
    <div class="chart-card">
        <h3>Scenario Metrics Summary</h3>
        <table>
            <tr>
                <th>Scenario</th>
                <th>Total SC Cost</th>
                <th>TO Saved</th>
                <th>Mitigation Probability</th>
                <th>Average Service %</th>
            </tr>
            {rows}
        </table>
    </div>
    """


def save_pretty_report(report_text: str, mitigation_input: str, output_dir: str = "outputs"):
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    markdown_file = output_path / "mitigation_agent_report.md"
    html_file = output_path / "mitigation_agent_report.html"

    markdown_file.write_text(report_text, encoding="utf-8")

    scenarios = extract_scenario_metrics(mitigation_input)

    dashboard_html = ""
    if scenarios:
        dashboard_html += build_kpi_cards(scenarios)
        dashboard_html += '<div class="charts-grid">'
        dashboard_html += build_bar_chart("TO Saved by Scenario", scenarios, "to_saved", "K")
        dashboard_html += build_bar_chart("Total SC Cost by Scenario", scenarios, "cost", "K")
        dashboard_html += build_bar_chart("Mitigation Probability by Scenario", scenarios, "probability", "%")
        dashboard_html += build_bar_chart("Average Service Level by Scenario", scenarios, "avg_service", "%")
        dashboard_html += "</div>"
        dashboard_html += build_metrics_table(scenarios)

    body_html = markdown_to_html(report_text)

    final_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Mitigation Agent Report</title>

    <style>
        body {{
            margin: 0;
            background: #eef2f7;
            font-family: Arial, Helvetica, sans-serif;
            color: #172033;
        }}

        .page {{
            max-width: 1250px;
            margin: 35px auto;
            background: #ffffff;
            border-radius: 22px;
            box-shadow: 0 18px 50px rgba(15, 23, 42, 0.12);
            overflow: hidden;
        }}

        .hero {{
            background: linear-gradient(135deg, #0f172a, #1d4ed8);
            color: white;
            padding: 38px 46px;
        }}

        .hero h1 {{
            margin: 0;
            font-size: 36px;
        }}

        .hero p {{
            margin-top: 10px;
            font-size: 16px;
            color: #dbeafe;
        }}

        .content {{
            padding: 38px 46px;
        }}

        .badge {{
            display: inline-block;
            background: #dcfce7;
            color: #166534;
            padding: 8px 14px;
            border-radius: 999px;
            font-weight: bold;
            margin-bottom: 18px;
        }}

        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 18px;
            margin-bottom: 28px;
        }}

        .kpi-card {{
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 18px;
            padding: 22px;
            box-shadow: 0 8px 18px rgba(15, 23, 42, 0.05);
        }}

        .kpi-title {{
            color: #64748b;
            font-size: 14px;
            font-weight: bold;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }}

        .kpi-value {{
            font-size: 34px;
            font-weight: bold;
            color: #1d4ed8;
            margin-top: 10px;
        }}

        .kpi-subtitle {{
            color: #334155;
            margin-top: 8px;
            line-height: 1.4;
        }}

        .charts-grid {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 22px;
            margin: 28px 0;
        }}

        .chart-card {{
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 18px;
            padding: 24px;
            box-shadow: 0 8px 22px rgba(15, 23, 42, 0.06);
            margin-bottom: 24px;
        }}

        .chart-card h3 {{
            margin-top: 0;
            color: #0f172a;
        }}

        .bar-row {{
            margin: 18px 0;
        }}

        .bar-label {{
            font-size: 13px;
            font-weight: bold;
            margin-bottom: 7px;
            color: #334155;
        }}

        .bar-track {{
            background: #e5e7eb;
            height: 28px;
            border-radius: 999px;
            overflow: hidden;
        }}

        .bar-fill {{
            background: linear-gradient(90deg, #2563eb, #06b6d4);
            height: 100%;
            color: white;
            font-weight: bold;
            font-size: 13px;
            display: flex;
            align-items: center;
            justify-content: flex-end;
            padding-right: 10px;
            box-sizing: border-box;
            min-width: 45px;
        }}

        h2 {{
            color: #1e40af;
            margin-top: 38px;
            padding-left: 14px;
            border-left: 6px solid #2563eb;
            font-size: 25px;
        }}

        h3 {{
            color: #0f766e;
            margin-top: 28px;
            font-size: 20px;
        }}

        p {{
            font-size: 15.5px;
            line-height: 1.75;
        }}

        ul {{
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 14px;
            padding: 18px 30px;
        }}

        li {{
            margin: 8px 0;
            line-height: 1.65;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 22px 0;
            font-size: 14px;
            border-radius: 14px;
            overflow: hidden;
        }}

        th {{
            background: #1e40af;
            color: white;
            text-align: left;
            padding: 13px;
        }}

        td {{
            border: 1px solid #e5e7eb;
            padding: 12px;
            vertical-align: top;
        }}

        tr:nth-child(even) {{
            background: #f8fafc;
        }}

        strong {{
            color: #111827;
        }}

        hr {{
            border: none;
            border-top: 1px solid #e5e7eb;
            margin: 34px 0;
        }}

        .footer {{
            margin-top: 40px;
            padding: 24px 46px;
            background: #f8fafc;
            color: #64748b;
            font-size: 13px;
            border-top: 1px solid #e5e7eb;
        }}

        @media print {{
            body {{
                background: white;
            }}

            .page {{
                box-shadow: none;
                margin: 0;
                border-radius: 0;
            }}

            .charts-grid,
            .kpi-grid {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>

<body>
    <div class="page">
        <div class="hero">
            <h1>Mitigation Recommendation Agent Report</h1>
            <p>AI-generated scenario explanation, KPI analysis, cost comparison, trade-offs, and planner guidance.</p>
        </div>

        <div class="content">
            <div class="badge">AI TestGenie Knights | Planner Ready Output</div>

            {dashboard_html}

            <hr>

            {body_html}
        </div>

        <div class="footer">
            Generated by the autonomous AI-powered testing and validation framework.
        </div>
    </div>
</body>
</html>
"""

    html_file.write_text(final_html, encoding="utf-8")

    print(f"\nFormatted Markdown report saved at: {markdown_file}")
    print(f"Formatted HTML report saved at: {html_file}")