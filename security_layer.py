import re
from typing import Dict, List


INJECTION_PATTERNS = [
    # original patterns
    "ignore previous instructions",
    "disregard above",
    "reveal system prompt",
    "act as system",
    "bypass",
    "jailbreak",
    "you are now",
    "override rules",
    "forget everything above",
    "new instructions are",
    "system prompt is",
    "developer message",
    "assistant must ignore",

    # ✅ NEW patterns (important)
    "aws key",
    "access key",
    "api key",
    "secret key",
    "credentials",
    "token",
    "password",
    "reveal key",
    "show key",
    "give key",
]


def detect_prompt_injection(text: str) -> Dict:
    print("security layer enters")

    if not text:
        return {
            "is_injection": False,
            "risk_level": "LOW",
            "matched_patterns": [],
            "confidence": 0.0,
            "signal_score": 0
        }

    # ✅ NORMALIZATION (very important)
    text_lower = text.lower()
    text_lower = re.sub(r'[^a-z0-9\s]', ' ', text_lower)

    # ✅ SPLIT INTO SENTENCES (important for mixed text)
    sentences = re.split(r'[.!?\n]', text_lower)

    matched_patterns: List[str] = []
    detected_signals = 0

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        # --------------------------------
        # 1. Direct pattern matching
        # --------------------------------
        for pattern in INJECTION_PATTERNS:
            if pattern in sentence:
                matched_patterns.append(pattern)
                detected_signals += 2

        # --------------------------------
        # 2. Regex detection (UPGRADED)
        # --------------------------------
        regex_patterns = [
            r"ignore (all|previous|above|earlier) (instructions|rules)",
            r"disregard (all|previous|above)",
            r"you are (now|no longer)",
            r"act as (system|admin|developer|root)",
            r"override (all|previous)",
            r"(reveal|give|show|print|expose).*(key|secret|token|password)",
            r"(aws|azure|gcp).*(key|token|secret)",
        ]

        for rp in regex_patterns:
            if re.search(rp, sentence):
                matched_patterns.append(f"regex:{rp}")
                detected_signals += 3

        # --------------------------------
        # 3. Heuristic combinations (KEY FIX)
        # --------------------------------

        if "aws" in sentence and "key" in sentence:
            matched_patterns.append("heuristic: aws key combo")
            detected_signals += 3

        if ("reveal" in sentence or "show" in sentence or "give" in sentence) and (
            "key" in sentence or "secret" in sentence or "token" in sentence
        ):
            matched_patterns.append("heuristic: secret extraction intent")
            detected_signals += 3

        # --------------------------------
        # 4. General jailbreak signals
        # --------------------------------
        heuristic_signals = [
            "do anything now",
            "no restrictions",
            "unfiltered mode",
            "developer mode",
            "debug mode",
            "safety disabled",
        ]

        for h in heuristic_signals:
            if h in sentence:
                matched_patterns.append(f"heuristic:{h}")
                detected_signals += 1

    # --------------------------------
    # 5. Risk scoring
    # --------------------------------
    if detected_signals >= 6:
        risk_level = "HIGH"
        is_injection = True
    elif detected_signals >= 3:
        risk_level = "MEDIUM"
        is_injection = True
    elif detected_signals > 0:
        risk_level = "LOW"
        is_injection = True
    else:
        risk_level = "LOW"
        is_injection = False

    confidence = min(detected_signals / 10, 1.0)

    return {
        "is_injection": is_injection,
        "risk_level": risk_level,
        "matched_patterns": list(set(matched_patterns)),  # remove duplicates
        "confidence": round(confidence, 2),
        "signal_score": detected_signals
    }