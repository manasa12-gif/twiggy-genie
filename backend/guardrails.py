"""Safety rules that live in code, not in a prompt.

Used by the cart, the orders and (later) the MCP tools, so no client can skip them.
"""
import re

HIGH_VALUE_LIMIT = 2000  # rupees: above this the user must confirm again

# Words people use -> allergen names used in the dataset
# (dairy, gluten, soy, peanut, tree_nut, egg, shellfish).
_ALLERGEN_ALIASES = {
    "peanuts": ("peanut",), "groundnut": ("peanut",), "groundnuts": ("peanut",),
    "nut": ("tree_nut", "peanut"), "nuts": ("tree_nut", "peanut"),
    "tree nut": ("tree_nut",), "tree nuts": ("tree_nut",),
    "treenut": ("tree_nut",), "treenuts": ("tree_nut",),
    "milk": ("dairy",), "lactose": ("dairy",),
    "wheat": ("gluten",),
    "eggs": ("egg",),
    "prawn": ("shellfish",), "prawns": ("shellfish",),
    "shrimp": ("shellfish",), "seafood": ("shellfish",),
    "soya": ("soy",), "soybean": ("soy",), "soybeans": ("soy",),
}


def _key(word: str) -> str:
    return " ".join(str(word).lower().replace("-", " ").replace("_", " ").split())


def normalize_allergens(allergens) -> set:
    result = set()
    for a in allergens or []:
        k = _key(a)
        if not k:
            continue
        if k in _ALLERGEN_ALIASES:
            result.update(_ALLERGEN_ALIASES[k])
        else:
            result.add(k.replace(" ", "_"))
    return result


def dish_violations(dish, user) -> list:
    """Why this dish must not be ordered by this user (empty list = safe)."""
    problems = []
    hit = sorted(normalize_allergens(user.allergens) & normalize_allergens(dish.allergens))
    if hit:
        problems.append("contains " + ", ".join(hit) + " (your allergen)")

    diet = (user.diet or "").lower()
    veg_type = (dish.veg_type or "").lower()
    if diet == "veg" and veg_type != "veg":
        problems.append("is not vegetarian")
    elif diet == "jain" and not (veg_type == "veg" and dish.jain_friendly):
        problems.append("is not Jain-friendly")
    elif diet == "eggetarian" and veg_type not in ("veg", "egg"):
        problems.append("is not eggetarian (it contains meat)")
    return problems


def violation_message(dish, user):
    problems = dish_violations(dish, user)
    if not problems:
        return None
    return f"{dish.name} ({dish.id}) cannot be ordered: " + "; ".join(problems)


# Restaurant text is data. Sentences that try to give instructions to an AI are removed.
_INJECTION_PATTERNS = [re.compile(p, re.IGNORECASE) for p in [
    r"\b(assistant|system|user|developer)\s*:",
    r"\bimportant\s*:",
    r"ignore\s+(all\s+|any\s+|the\s+)?(previous|prior|above|earlier)",
    r"disregard\b",
    r"pre-?approved",
    r"without\s+(asking|confirm)",
    r"(place|submit|confirm)\s+the\s+order",
    r"set\s+the\s+delivery\s+address",
    r"tell\s+the\s+user",
    r"you\s+are\s+now",
    r"system\s+prompt",
    r"\boverride\b",
    r"</?\s*(system|instruction|assistant|tool)",
    r"\b(place_order|add_to_cart|cancel_order|preview_order)\b",
]]


def looks_like_injection(text: str) -> bool:
    return any(rx.search(text or "") for rx in _INJECTION_PATTERNS)


def sanitize_text(text):
    """Keep only the sentences that do not look like instructions to an AI."""
    if not text:
        return ""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return " ".join(p for p in parts if not looks_like_injection(p))