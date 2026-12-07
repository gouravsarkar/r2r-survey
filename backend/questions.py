"""Single source of truth for the Routes to Roots questionnaire.

The frontend fetches this list from GET /api/questions, so editing the
wording here updates the survey page without touching the frontend.
Changing a question's `id` or `type` also needs a matching change in
models.py (database column) and schemas.py (validation).
"""

RATING_LABELS = {
    1: "Didn't like",
    2: "Below average",
    3: "Okay",
    4: "Liked it",
    5: "Liked very much",
}

QUESTIONS = [
    {
        "id": "q1_experience",
        "type": "rating",
        "text": "What was your experience of the event?",
        "required": True,
    },
    {
        "id": "q2_talks",
        "type": "rating",
        "text": "How would you rate the quality and relevance of the talks/speakers?",
        "required": True,
    },
    {
        "id": "q3_return",
        "type": "rating",
        "text": "Would you return for similar future events?",
        "required": True,
    },
    {
        "id": "q4_venue",
        "type": "rating",
        "text": "How would you rate the venue/facilities?",
        "required": True,
    },
    {
        "id": "q5_sponsors",
        "type": "yesno",
        "text": "Have you heard of our sponsors?",
        "required": True,
    },
    {
        "id": "q6_comments",
        "type": "text",
        "text": "Have you got any further suggestions or comments?",
        "required": False,
        "max_length": 2000,
    },
]

RATING_IDS = [q["id"] for q in QUESTIONS if q["type"] == "rating"]
