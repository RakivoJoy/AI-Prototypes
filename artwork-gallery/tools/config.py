"""Configuration for LM Studio API connection."""

# LM Studio API endpoint (default when running locally)
LM_STUDIO_BASE_URL = "http://localhost:1234/v1"

# Model name as shown in LM Studio (adjust to your loaded model)
MODEL_NAME = "google/gemma-3-4b"

# Generation parameters
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MAX_TOKENS = 2000

# Schema path (relative to this file)
SCHEMA_PATH = "../data/schema.json"

# Valid medium types (must match schema enum)
VALID_MEDIUMS = [
    "painting",
    "sculpture",
    "print",
    "drawing",
    "digital",
    "mixed-media",
    "photography",
    "installation"
]
