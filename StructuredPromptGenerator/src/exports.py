"""Convert validated Primo documents to line-oriented element text."""

from src.generation import JsonObject
from src.primo import validate_primo


def element_texts(document: JsonObject) -> dict[str, str]:
    """Return eight A/B lines and sixteen C/D lines, ending each file with LF.

    First styles precede second styles, in concept order. Only exports normalize
    embedded line breaks and replace commas with semicolons for delimiter-based
    readers; the canonical descriptions in JSON remain unchanged.
    """
    validate_primo(document)
    batch = document["batch"]
    return {
        letter: "".join(
            " ".join(source[letter]["text"].splitlines()).replace(",", ";") + "\n"
            for source in batch["concepts" if letter in "AB" else "styles"]
        )
        for letter in "ABCD"
    }
