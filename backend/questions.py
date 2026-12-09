"""Single source of truth for the Routes to Roots questionnaire.

The frontend fetches this list from GET /api/questions, so editing the
wording here updates the survey page without touching the frontend.
Changing a question's `id` or `type` also needs a matching change in
models.py (database column) and schemas.py (validation).
"""

# Each rating question has its own wording for the 1-5 scale (1 = lowest, 5 = highest).
QUALITY_LABELS = {1: "Poor", 2: "Fair", 3: "Good", 4: "Very good", 5: "Excellent"}
USEFULNESS_LABELS = {
    1: "Not useful",
    2: "Slightly useful",
    3: "Useful",
    4: "Very useful",
    5: "Extremely useful",
}
LIKELIHOOD_LABELS = {1: "Definitely not", 2: "Unlikely", 3: "Maybe", 4: "Likely", 5: "Definitely"}

QUESTIONS = [
    {
        "id": "q1_experience",
        "type": "rating",
        "text": "Experience of the event",
        "labels": QUALITY_LABELS,
        "required": True,
    },
    {
        "id": "q2_talks",
        "type": "rating",
        "text": "Quality and relevance of talks",
        "labels": USEFULNESS_LABELS,
        "required": True,
    },
    {
        "id": "q3_return",
        "type": "rating",
        "text": "Would you return to such events?",
        "labels": LIKELIHOOD_LABELS,
        "required": True,
    },
    {
        "id": "q4_venue",
        "type": "rating",
        "text": "Venue and facilities",
        "labels": QUALITY_LABELS,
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
