"""Convert validated Primo documents to line-oriented element text."""

from src.generation import JsonObject
from src.primo import validate_primo


def element_texts(document: JsonObject) -> dict[str, str]:
    """Return eight A/B lines and sixteen C/D lines, ending each file with LF.

    First styles precede second styles, in concept order. Only exports normalize
    embedded line breaks; the canonical descriptions in JSON remain unchanged.
    """
    validate_primo(document)
    batch = document["batch"]
    return {
        letter: element_lines(batch["concepts" if letter in "AB" else "styles"], letter)
        for letter in "ABCD"
    }


def element_lines(items: list[JsonObject], letter: str) -> str:
    """Write one LF-terminated line per validated element."""
    return "".join(" ".join(item[letter]["text"].splitlines()) + "\n" for item in items)
