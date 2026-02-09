# Artwork Generator Tool

Generate artwork descriptions, ASCII art, and color palettes using local LLMs via LM Studio.

## Prerequisites

1. **Python 3.14+** installed
2. **LM Studio** running with a model loaded (e.g., Google Gemma 3-4b)
3. **LM Studio API server** enabled (Server → Start Server)
   - Default endpoint: `http://localhost:1234/v1`

## Setup

```bash
cd artwork-gallery/tools
pip install -r requirements.txt
```

## Configuration

Edit `config.py` to match your LM Studio setup:

```python
LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
MODEL_NAME = "gemma-3-4b"  # Or whatever model you loaded in LM Studio
```

## Usage

### 1. Create Input File

Create a CSV file with basic artwork information:

```csv
title,artist,year,medium
The Starry Night,Vincent van Gogh,1889,painting
The Thinker,Auguste Rodin,1904,sculpture
```

See `input_example.csv` for the template.

**Supported medium values:** `painting`, `sculpture`, `print`, `drawing`, `digital`, `mixed-media`, `photography`, `installation`

### 2. Generate Artworks

```bash
python generate_artworks.py input.csv output.json
```

The tool will:
1. Read each artwork from the CSV
2. Call LM Studio to generate:
   - Summary (10-200 chars)
   - Description (50-2000 chars)
   - ASCII art (multi-line with 3-color regions)
   - Color region mapping (identifies distinct visual areas to apply primary/secondary/accent colors)
   - Color palette (primary, secondary, accent hex codes)
3. Validate against `../data/schema.json`
4. Write complete artwork objects to `output.json`

### 3. Review and Merge

```bash
# Preview the generated JSON
cat output.json

# Manually merge into ../data/artworks.json
```

Open `../data/artworks.json` and append the generated artwork objects to the `artworks` array.

## Options

```bash
# Dry run (preview prompts without generating)
python generate_artworks.py input.csv --dry-run

# Regenerate only failed items
python generate_artworks.py input.csv output.json --retry-failed

# Custom temperature (0.0-2.0, default: 0.7)
python generate_artworks.py input.csv output.json --temperature 0.9

# Skip ASCII art generation (faster, manual ASCII required)
python generate_artworks.py input.csv output.json --skip-ascii
```

## Troubleshooting

### "Connection refused"
- Ensure LM Studio server is running
- Check the API endpoint in `config.py`

### "Schema validation failed"
- Review the error details in console
- Common issues: summary too short/long, invalid hex colors, missing fields

### Poor ASCII art quality
- Try adjusting temperature (lower = more consistent)
- Use `--skip-ascii` and create ASCII art manually
- Provide more detailed descriptions in the CSV

## How Color Mapping Works

The generator creates **3-color ASCII art** by:

1. **Generating ASCII**: Creates the visual representation using standard ASCII characters
2. **Analyzing composition**: LLM identifies distinct visual regions in the artwork
3. **Mapping colors**: Assigns primary/secondary/accent colors to different regions based on:
   - Main subject vs background
   - Foreground vs middle-ground vs background
   - Focal points and highlights

Each color region specifies:
- Line range (`startLine` to `endLine`)
- Optional column range for partial-line coloring
- Color key (`primary`, `secondary`, or `accent`)

If color mapping fails, a default 3-region split (top/middle/bottom) is applied.

## Advanced: Custom Prompts

Edit prompt templates in `generate_artworks.py`:

```python
DESCRIPTION_PROMPT = """..."""
ASCII_PROMPT = """..."""
COLOR_MAP_PROMPT = """..."""  # Controls how regions are identified
PALETTE_PROMPT = """..."""
```

## Schema Reference

Generated JSON must match `../data/schema.json`:

- `id`: lowercase alphanumeric + hyphens (auto-generated from title)
- `summary`: 10-200 characters
- `description`: 50-2000 characters
- `ascii.lines`: array of strings (3-60 lines)
- `ascii.width`: 10-120 characters
- `ascii.height`: 3-60 lines
- `ascii.colorMap`: array of color regions (optional, auto-generated)
  - Each region: `startLine`, `endLine`, optional `startCol`/`endCol`, `colorKey`
- `palette`: 3 hex colors (`#RRGGBB` format)
