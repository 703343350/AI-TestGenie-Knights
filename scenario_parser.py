"""
Module for parsing mitigation scenario inputs into structured data.

This module provides functions to parse a raw mitigation input text into
structured Python objects. Structured representations make it easier to
perform validation, generate test cases, and interface with downstream
agents or models.

Example:
    The following demonstrates how to use the parser:

    >>> from scenario_parser import parse_mitigation_input
    >>> input_text = "Your raw mitigation input goes here"
    >>> scenarios = parse_mitigation_input(input_text)
    >>> for scenario in scenarios:
    ...     print(scenario.name, scenario.actions)
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import re


@dataclass
class Scenario:
    """Represents a mitigation scenario with structured fields.

    Attributes:
        name: Scenario name.
        actions: List of actions described for this scenario.
        cost: Dictionary describing cost items and values.
        service_impact: Dictionary mapping SKU names to service percentages or
            `None` if not provided.
        to_saved: Optional total savings (TO Saved) value.
        probability: Optional mitigation probability.
    """

    name: str
    actions: List[str] = field(default_factory=list)
    cost: Dict[str, str] = field(default_factory=dict)
    service_impact: Dict[str, Optional[str]] = field(default_factory=dict)
    to_saved: Optional[str] = None
    probability: Optional[str] = None


SCENARIO_REGEX = re.compile(r"Scenario\s+(\d+):\s*\nName:\s*(.*?)\nActions:\s*(.*?)\nCost:\s*(.*?)\nService Impact:\s*(.*?)\nTO Saved:\s*(.*?)\nMitigation Probability:\s*(.*?)\n", re.DOTALL)


def parse_mitigation_input(input_text: str) -> List[Scenario]:
    """Parses a mitigation input string into a list of ``Scenario`` objects.

    Args:
        input_text: The raw mitigation input containing multiple scenarios.

    Returns:
        A list of ``Scenario`` objects parsed from the input text. If no
        scenarios are found, an empty list is returned.
    """
    scenarios: List[Scenario] = []
    for match in SCENARIO_REGEX.finditer(input_text):
        (_, name, actions_block, cost_block, service_block,
         to_saved, probability) = match.groups()

        # Parse actions: each line starting with a dash
        actions = [line.strip(" -") for line in actions_block.strip().split("\n") if line.strip()]

        # Parse cost block into key-value pairs
        cost: Dict[str, str] = {}
        for line in cost_block.strip().split("\n"):
            if ":" in line:
                k, v = line.split(":", 1)
                cost[k.strip()] = v.strip()

        # Parse service impact into a dictionary
        service_impact: Dict[str, Optional[str]] = {}
        # Each line might be "- SKU: XX% projected service" or similar
        for line in service_block.strip().split("\n"):
            line = line.strip(" -")
            if not line:
                continue
            parts = line.split(":", 1)
            if len(parts) == 2:
                sku = parts[0].strip()
                value = parts[1].strip()
                service_impact[sku] = value
            else:
                # If service level not provided, mark as None
                service_impact[line] = None

        scenario = Scenario(
            name=name.strip(),
            actions=actions,
            cost=cost,
            service_impact=service_impact,
            to_saved=to_saved.strip() if to_saved and to_saved.strip() else None,
            probability=probability.strip() if probability and probability.strip() else None,
        )
        scenarios.append(scenario)
    return scenarios