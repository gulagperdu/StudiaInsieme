"""Shared constants: school subjects, levels, roles and limits."""

SUBJECTS = [
    "Matematica",
    "Fisica",
    "Chimica",
    "Storia",
    "Inglese",
    "Italiano",
    "Tecnologia",
    "Informatica",
]

# value stored in the database -> label shown to the user
LEVELS = {
    "seconda": "Seconda",
    "prima": "Prima",
    "terminale": "Terminale",
}

ROLE_STUDENT = "studente"
ROLE_TEACHER = "professore"

MAX_UPLOAD_MB = 5
ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

SHEETS_PER_PAGE = 9
CHAT_MAX_LENGTH = 500
