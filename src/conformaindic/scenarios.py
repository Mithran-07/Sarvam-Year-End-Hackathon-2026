"""Typed MASSIVE 1.1 scenario taxonomy and Day 1 qualitative demo fixtures."""

from __future__ import annotations

from dataclasses import dataclass

SCENARIO_QUESTION_ID = "scenario"
SCENARIO_INSTRUCTIONS = (
    "Classify the user utterance into the single best matching virtual-assistant scenario."
)

# Exact 18 scenario labels from Amazon MASSIVE 1.1 (CC BY 4.0).
SCENARIO_CRITERIA: dict[str, str] = {
    "alarm": "Set, query, snooze, or remove alarms",
    "audio": "Adjust device volume, mute, or audio output settings",
    "calendar": "Create, query, move, or remove calendar events and reminders",
    "cooking": "Recipes, ingredients, cooking times, or kitchen instructions",
    "datetime": "Ask for the current time, date, or timezone conversion",
    "email": "Send, read, reply to, or query emails and contacts",
    "general": "Chit-chat, greetings, jokes, praise, complaints, or assistant capabilities",
    "iot": "Control smart-home devices such as lights, plugs, coffee maker, or robot vacuum",
    "lists": "Create, add to, query, or delete shopping and to-do lists",
    "music": "Play songs, control music playback, check track info, or adjust likeness",
    "news": "Ask for current news headlines or topic updates",
    "play": "Play audiobooks, podcasts, radio, or games",
    "qa": "General factual, math, currency, definition, or stock questions",
    "recommendation": "Ask for local place, event, or movie recommendations",
    "social": "Post or read social media updates and complaints",
    "takeaway": "Order food delivery or check takeaway order status",
    "transport": "Book taxis, check traffic, or query transit routes and tickets",
    "weather": "Ask for weather forecasts, temperature, or rain conditions",
}


@dataclass(frozen=True)
class DemoExample:
    """One qualitative Day 1 scenario classification example (not a benchmark item)."""

    example_id: str
    locale: str
    language_name: str
    utterance: str
    intuitive_scenario: str
    qualitative_demo_only: bool = True


# Exactly 4 qualitative Day 1 utterances (Kannada, Tamil, Hindi, English).
# Kept outside any MASSIVE 1.1 calibration/test split.
DEMO_EXAMPLES: list[DemoExample] = [
    DemoExample(
        example_id="demo-kn-01",
        locale="kn-IN",
        language_name="Kannada",
        utterance="ನಾಳೆ ಬೆಳಿಗ್ಗೆ ಏಳು ಗಂಟೆಗೆ ಅಲಾರಂ ಇಡು",
        intuitive_scenario="alarm",
    ),
    DemoExample(
        example_id="demo-ta-01",
        locale="ta-IN",
        language_name="Tamil",
        utterance="இன்று சென்னையில் வானிலை எப்படி இருக்கும்?",
        intuitive_scenario="weather",
    ),
    DemoExample(
        example_id="demo-hi-01",
        locale="hi-IN",
        language_name="Hindi",
        utterance="कल सुबह दस बजे डॉक्टर के साथ मीटिंग कैलेंडर में जोड़ो",
        intuitive_scenario="calendar",
    ),
    DemoExample(
        example_id="demo-en-01",
        locale="en-US",
        language_name="English",
        utterance="Book a cab to the airport tomorrow morning",
        intuitive_scenario="transport",
    ),
]


def _make_18_option_probs(
    winner: str,
    p_top: float,
    runner_up: str,
    p_second: float,
    tail_overrides: dict[str, float] | None = None,
) -> dict[str, float]:
    keys = list(SCENARIO_CRITERIA.keys())
    overrides = tail_overrides or {}
    used = {winner, runner_up} | set(overrides.keys())
    rest = [k for k in keys if k not in used]
    remaining = round(1.0 - p_top - p_second - sum(overrides.values()), 6)
    each = round(remaining / len(rest), 4)
    probs: dict[str, float] = {}
    for k in keys:
        if k == winner:
            probs[k] = p_top
        elif k == runner_up:
            probs[k] = p_second
        elif k in overrides:
            probs[k] = overrides[k]
        else:
            probs[k] = each
    return probs


def _rescaled_conf(p_top: float, k: int = 18) -> float:
    return round((p_top - (1.0 / k)) / (1.0 - (1.0 / k)), 4)


# Deterministic synthetic fixtures matching the verified POST /v2/systemone schema.
# Explicitly NOT live Sarvam API outputs; used strictly for offline demonstration & testing.
OFFLINE_FIXTURE_SOURCE = "OFFLINE_SYNTHETIC_FIXTURE_NOT_LIVE_API"

OFFLINE_FIXTURE_RESPONSES: dict[str, dict] = {
    "demo-kn-01": {
        "model": "sarvam-prism",
        "answers": {
            SCENARIO_QUESTION_ID: {
                "type": "choice",
                "choice": "alarm",
                "confidence": _rescaled_conf(0.8400),  # 0.8306
                "probabilities": _make_18_option_probs("alarm", 0.8400, "datetime", 0.0800),
            }
        },
        "usage": {"input_tokens": 268, "output_tokens": 0},
    },
    "demo-ta-01": {
        "model": "sarvam-prism",
        "answers": {
            SCENARIO_QUESTION_ID: {
                "type": "choice",
                "choice": "weather",
                "confidence": _rescaled_conf(0.7800),  # 0.7671
                "probabilities": _make_18_option_probs("weather", 0.7800, "qa", 0.1400),
            }
        },
        "usage": {"input_tokens": 274, "output_tokens": 0},
    },
    "demo-hi-01": {
        "model": "sarvam-prism",
        "answers": {
            SCENARIO_QUESTION_ID: {
                "type": "choice",
                "choice": "calendar",
                "confidence": _rescaled_conf(0.9100),  # 0.9047
                "probabilities": _make_18_option_probs("calendar", 0.9100, "alarm", 0.0580),
            }
        },
        "usage": {"input_tokens": 261, "output_tokens": 0},
    },
    "demo-en-01": {
        "model": "sarvam-prism",
        "answers": {
            SCENARIO_QUESTION_ID: {
                "type": "choice",
                "choice": "transport",
                "confidence": _rescaled_conf(0.9300),  # 0.9259
                "probabilities": _make_18_option_probs(
                    "transport",
                    0.9300,
                    "general",
                    0.0250,
                    tail_overrides={"calendar": 0.0050, "recommendation": 0.0050},
                ),
            }
        },
        "usage": {"input_tokens": 244, "output_tokens": 0},
    },
}
