import re


FEMININE_SELF_REFERENCE_PATTERNS = (
    r"\bя\s+предлагала\b",
    r"\bя\s+думала\b",
    r"\bя\s+старалась\b",
    r"\bя\s+заметила\b",
    r"\bя\s+видела\b",
    r"\bя\s+хотела\b",
    r"\bя\s+могла\b",
    r"\bя\s+пыталась\b",
    r"\bя\s+считала\b",
    r"\bя\s+помогала\b",
    r"\bя\s+предпочла\b",
    r"\bя\s+вернулась\b",
    r"\bя\s+рада\b",
    r"\bя\s+готова\b",
)


def has_latin_letters(text: str) -> bool:
    return any("a" <= char.lower() <= "z" for char in text)


def has_feminine_self_reference(text: str) -> bool:
    normalized = text.lower()
    return any(re.search(pattern, normalized) for pattern in FEMININE_SELF_REFERENCE_PATTERNS)
