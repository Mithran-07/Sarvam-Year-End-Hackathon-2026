"""Verified Amazon MASSIVE 1.1 taxonomies (60 intents & 18 scenarios, kept distinct)."""

from __future__ import annotations

from conformaindic.governance.integrity import sha256_canonical
from conformaindic.scenarios import SCENARIO_CRITERIA

TAXONOMY_ID_SCENARIOS_18 = "massive-1.1-scenarios-18"
TAXONOMY_ID_INTENTS_60 = "massive-1.1-intents-60"

# Exact 18 scenario labels from Amazon MASSIVE 1.1 (CC BY 4.0).
MASSIVE_18_SCENARIO_CRITERIA: dict[str, str] = dict(SCENARIO_CRITERIA)

# Exact 60 intent IDs from AmazonScience/massive massive.py (CC BY 4.0), sorted alphabetically.
MASSIVE_60_INTENT_CRITERIA: dict[str, str] = {
    "alarm_query": "Check existing alarms",
    "alarm_remove": "Delete or cancel an alarm",
    "alarm_set": "Create or set an alarm",
    "audio_volume_down": "Decrease device volume",
    "audio_volume_mute": "Mute device audio",
    "audio_volume_other": "Other audio volume or output adjustment",
    "audio_volume_up": "Increase device volume",
    "calendar_query": "Ask about scheduled calendar events",
    "calendar_remove": "Delete or cancel a calendar event",
    "calendar_set": "Add or schedule a calendar event or reminder",
    "cooking_query": "Ask cooking-related questions (times, substitutions)",
    "cooking_recipe": "Request a recipe or ingredients",
    "datetime_convert": "Convert time or date across timezones",
    "datetime_query": "Ask for the current date or time",
    "email_addcontact": "Add a new contact entry",
    "email_query": "Read or search emails",
    "email_querycontact": "Look up contact details",
    "email_sendemail": "Compose or send an email",
    "general_greet": "Say hello or greet the assistant",
    "general_joke": "Ask the assistant to tell a joke",
    "general_quirky": "Chit-chat, praise, complaints, or quirky prompts",
    "iot_cleaning": "Start, stop, or control a robot vacuum/cleaner",
    "iot_coffee": "Brew or control a smart coffee maker",
    "iot_hue_lightchange": "Change smart light color",
    "iot_hue_lightdim": "Dim smart lights",
    "iot_hue_lightoff": "Turn off smart lights",
    "iot_hue_lighton": "Turn on smart lights",
    "iot_hue_lightup": "Brighten smart lights",
    "iot_wemo_off": "Turn off a smart plug or appliance",
    "iot_wemo_on": "Turn on a smart plug or appliance",
    "lists_createoradd": "Create a list or add items to a shopping/to-do list",
    "lists_query": "Read items on a list",
    "lists_remove": "Remove items from or delete a list",
    "music_dislikeness": "Mark a song or artist as disliked",
    "music_likeness": "Mark a song or artist as liked",
    "music_query": "Ask for song, artist, or album information",
    "music_settings": "Adjust music playback settings (repeat, shuffle)",
    "news_query": "Ask for current news headlines or topic updates",
    "play_audiobook": "Play an audiobook",
    "play_game": "Start or play a game",
    "play_music": "Play music, songs, or playlists",
    "play_podcasts": "Play a podcast",
    "play_radio": "Play a radio station",
    "qa_currency": "Convert currency or ask exchange rates",
    "qa_definition": "Ask for a word definition",
    "qa_factoid": "Ask a general factual knowledge question",
    "qa_maths": "Ask a math calculation question",
    "qa_stock": "Ask for stock price or market info",
    "recommendation_events": "Ask for local event recommendations",
    "recommendation_locations": "Ask for restaurant or place recommendations",
    "recommendation_movies": "Ask for movie recommendations",
    "social_post": "Post a message on social media",
    "social_query": "Check social media updates or feeds",
    "takeaway_order": "Order food delivery or takeaway",
    "takeaway_query": "Check status or options for takeaway food",
    "transport_query": "Ask about transit routes, schedules, or directions",
    "transport_taxi": "Book a taxi or cab",
    "transport_ticket": "Book or query transport tickets",
    "transport_traffic": "Check road traffic conditions",
    "weather_query": "Ask for weather forecast, temperature, or rain",
}

MASSIVE_60_INTENTS: tuple[str, ...] = tuple(MASSIVE_60_INTENT_CRITERIA.keys())

# Exact MASSIVE 1.1 intent -> scenario mapping.
INTENT_TO_SCENARIO: dict[str, str] = {
    intent: intent.split("_", 1)[0] for intent in MASSIVE_60_INTENTS
}


def get_taxonomy_criteria(taxonomy_id: str) -> dict[str, str]:
    if taxonomy_id == TAXONOMY_ID_SCENARIOS_18:
        return dict(MASSIVE_18_SCENARIO_CRITERIA)
    if taxonomy_id == TAXONOMY_ID_INTENTS_60:
        return dict(MASSIVE_60_INTENT_CRITERIA)
    raise ValueError(f"Unknown taxonomy_id: {taxonomy_id!r}.")


def get_taxonomy_sha256(taxonomy_id: str) -> str:
    criteria = get_taxonomy_criteria(taxonomy_id)
    return sha256_canonical({"taxonomy_id": taxonomy_id, "criteria": criteria})
