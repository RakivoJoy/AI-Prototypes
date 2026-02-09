#!/usr/bin/env python3
"""
Batch artwork generator using LM Studio API.

Generates descriptions, ASCII art, and color palettes for artworks,
validates against schema, and outputs JSON ready for artworks.json.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

import jsonschema
from openai import OpenAI

import config

# Fix Windows console encoding for emojis
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


# Prompt templates
DESCRIPTION_PROMPT = """You are an art curator writing for a digital gallery.

Artwork details:
- Title: {title}
- Artist: {artist}
- Year: {year}
- Medium: {medium}

Generate TWO text sections:

1. SUMMARY: A single captivating sentence (10-200 chars) that hooks the viewer
2. DESCRIPTION: A rich paragraph covering historical context, techniques, and impact

CRITICAL LENGTH LIMITS:
- SUMMARY: 10-200 characters (keep it very short!)
- DESCRIPTION: 50-2000 characters (maximum 2000, aim for 300-500)

Format your response EXACTLY as:
SUMMARY: [your one-sentence summary]

DESCRIPTION: [your concise paragraph, max 2000 characters]

Be engaging and informative but CONCISE. Stop writing when you hit the character limits."""

ASCII_PROMPT = """Create ASCII art representing: {title} by {artist} ({year})

Requirements:
- Use only standard ASCII characters (no emojis, no special Unicode)
- Width: 40-80 characters per line
- Height: 15-40 lines
- Capture the essence and composition of this {medium}
- Be creative with density patterns (spaces, dots, dashes, letters, symbols)

Output ONLY the ASCII art, no explanations, no markdown code blocks.
Start with the first line of art immediately."""

COLOR_MAP_PROMPT = """Analyze the ASCII art for "{title}" and identify 3 distinct visual regions that should be colored differently.

Consider the artwork's composition and identify:
1. PRIMARY region: Main subject or background (use "primary" color)
2. SECONDARY region: Supporting elements or middle-ground (use "secondary" color)
3. ACCENT region: Highlights, focal points, or details (use "accent" color)

ASCII art (line numbers for reference):
{ascii_with_numbers}

For each region, specify:
- Which lines it spans (startLine to endLine, 0-based indexing)
- Optionally: which columns (startCol to endCol) if it doesn't span the full width
- Which palette color to use: "primary", "secondary", or "accent"

Format your response EXACTLY as (provide 3-5 regions total):
REGION:
  startLine: 0
  endLine: 5
  colorKey: primary

REGION:
  startLine: 6
  endLine: 12
  startCol: 10
  endCol: 50
  colorKey: secondary

REGION:
  startLine: 13
  endLine: 20
  colorKey: accent

Make sure regions create visual hierarchy and don't all use the same color."""

PALETTE_PROMPT = """Suggest a color palette for: {title} by {artist}

Based on this {medium} from {year}, provide 3 hex colors:
1. PRIMARY: Dominant color (background or main subject)
2. SECONDARY: Supporting color (complementary element)
3. ACCENT: Pop of contrast (highlights, focal points)

Consider the artwork's mood, era, and visual composition.

Format your response EXACTLY as:
PRIMARY: #RRGGBB
SECONDARY: #RRGGBB
ACCENT: #RRGGBB

Example:
PRIMARY: #1e3a5f
SECONDARY: #f4a261
ACCENT: #e76f51"""


class ArtworkGenerator:
    """Generate artwork data using LM Studio API."""

    def __init__(self, base_url: str = config.LM_STUDIO_BASE_URL,
                 model: str = config.MODEL_NAME,
                 temperature: float = config.DEFAULT_TEMPERATURE):
        self.client = OpenAI(
            base_url=base_url,
            api_key="not-needed"  # LM Studio doesn't require API keys
        )
        self.model = model
        self.temperature = temperature

    def _call_llm(self, prompt: str, max_tokens: int = config.DEFAULT_MAX_TOKENS) -> str:
        """Call LM Studio API and return response text."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"❌ LLM call failed: {e}", file=sys.stderr)
            raise

    def generate_descriptions(self, title: str, artist: str, year: int, medium: str) -> Dict[str, str]:
        """Generate summary and description."""
        prompt = DESCRIPTION_PROMPT.format(
            title=title,
            artist=artist,
            year=year,
            medium=medium
        )

        response = self._call_llm(prompt)

        # Parse response
        summary_match = re.search(r'SUMMARY:\s*(.+?)(?=\n\s*DESCRIPTION:|$)', response, re.DOTALL)
        desc_match = re.search(r'DESCRIPTION:\s*(.+)', response, re.DOTALL)

        summary = summary_match.group(1).strip() if summary_match else ""
        description = desc_match.group(1).strip() if desc_match else ""

        # Validation and truncation
        if len(summary) > 200:
            print(f"⚠️  Summary too long ({len(summary)} chars), truncating to 200", file=sys.stderr)
            summary = summary[:197] + "..."
        elif len(summary) < 10:
            print(f"⚠️  Summary too short ({len(summary)} chars)", file=sys.stderr)

        if len(description) > 2000:
            print(f"⚠️  Description too long ({len(description)} chars), truncating to 2000", file=sys.stderr)
            # Find last sentence boundary before 2000 chars
            description = description[:1997] + "..."
        elif len(description) < 50:
            print(f"⚠️  Description too short ({len(description)} chars)", file=sys.stderr)

        return {
            "summary": summary,
            "description": description
        }

    def generate_ascii_art(self, title: str, artist: str, year: int, medium: str) -> Dict[str, any]:
        """Generate ASCII art with color mapping."""
        # First, generate the ASCII art
        prompt = ASCII_PROMPT.format(
            title=title,
            artist=artist,
            year=year,
            medium=medium
        )

        response = self._call_llm(prompt, max_tokens=3000)

        # Clean up response (remove markdown code blocks if present)
        lines = response.strip().split('\n')
        cleaned_lines = []
        in_code_block = False

        for line in lines:
            if line.strip().startswith('```'):
                in_code_block = not in_code_block
                continue
            if not in_code_block or not line.strip().startswith('```'):
                cleaned_lines.append(line.rstrip())

        # Remove leading/trailing empty lines
        while cleaned_lines and not cleaned_lines[0].strip():
            cleaned_lines.pop(0)
        while cleaned_lines and not cleaned_lines[-1].strip():
            cleaned_lines.pop()

        # Truncate if too tall
        if len(cleaned_lines) > 60:
            print(f"⚠️  ASCII too tall ({len(cleaned_lines)} lines), truncating to 60", file=sys.stderr)
            cleaned_lines = cleaned_lines[:60]

        width = max(len(line) for line in cleaned_lines) if cleaned_lines else 0
        height = len(cleaned_lines)

        # Validation
        if not (10 <= width <= 120):
            print(f"⚠️  ASCII width out of range: {width}", file=sys.stderr)
        if height < 3:
            print(f"⚠️  ASCII too short: {height} lines", file=sys.stderr)

        # Generate color mapping
        print("   🎨 Generating color regions...")
        color_map = self.generate_color_map(title, cleaned_lines)

        return {
            "lines": cleaned_lines,
            "width": width,
            "height": height,
            "colorMap": color_map
        }

    def generate_color_map(self, title: str, ascii_lines: List[str]) -> List[Dict]:
        """Generate color region mappings for ASCII art."""
        # Create numbered ASCII for reference
        ascii_with_numbers = '\n'.join(
            f"{i:3d} | {line}" for i, line in enumerate(ascii_lines)
        )

        prompt = COLOR_MAP_PROMPT.format(
            title=title,
            ascii_with_numbers=ascii_with_numbers
        )

        try:
            response = self._call_llm(prompt, max_tokens=1000)
            color_map = self._parse_color_map_response(response, len(ascii_lines))

            if len(color_map) < 2:
                print(f"⚠️  Only {len(color_map)} color regions generated, expected at least 2", file=sys.stderr)

            return color_map
        except Exception as e:
            print(f"⚠️  Failed to generate color map: {e}", file=sys.stderr)
            # Return a default 3-region color map
            return self._create_default_color_map(len(ascii_lines))

    def _parse_color_map_response(self, response: str, num_lines: int) -> List[Dict]:
        """Parse LLM response into color region objects."""
        regions = []
        current_region = {}

        for line in response.split('\n'):
            line = line.strip()

            if line.upper().startswith('REGION:'):
                # Save previous region if it exists
                if current_region and 'startLine' in current_region and 'endLine' in current_region:
                    regions.append(current_region)
                current_region = {}

            elif ':' in line:
                key, value = line.split(':', 1)
                key = key.strip()
                value = value.strip()

                if key in ['startLine', 'endLine', 'startCol', 'endCol']:
                    try:
                        current_region[key] = int(value)
                    except ValueError:
                        continue
                elif key == 'colorKey' and value in ['primary', 'secondary', 'accent']:
                    current_region['colorKey'] = value

        # Add last region
        if current_region and 'startLine' in current_region and 'endLine' in current_region:
            regions.append(current_region)

        # Validate and clamp line numbers
        valid_regions = []
        for region in regions:
            region['startLine'] = max(0, min(region['startLine'], num_lines - 1))
            region['endLine'] = max(0, min(region['endLine'], num_lines - 1))

            if region['startLine'] <= region['endLine'] and 'colorKey' in region:
                valid_regions.append(region)

        return valid_regions

    def _create_default_color_map(self, num_lines: int) -> List[Dict]:
        """Create a default 3-region color map when LLM generation fails."""
        third = num_lines // 3
        return [
            {
                "startLine": 0,
                "endLine": third - 1,
                "colorKey": "primary"
            },
            {
                "startLine": third,
                "endLine": third * 2 - 1,
                "colorKey": "secondary"
            },
            {
                "startLine": third * 2,
                "endLine": num_lines - 1,
                "colorKey": "accent"
            }
        ]

    def generate_palette(self, title: str, artist: str, year: int, medium: str) -> Dict[str, str]:
        """Generate color palette."""
        prompt = PALETTE_PROMPT.format(
            title=title,
            artist=artist,
            year=year,
            medium=medium
        )

        response = self._call_llm(prompt, max_tokens=200)

        # Parse hex colors
        hex_pattern = r'#[0-9A-Fa-f]{6}'
        colors = re.findall(hex_pattern, response)

        # Extract by label
        primary = secondary = accent = "#000000"

        primary_match = re.search(r'PRIMARY:\s*(#[0-9A-Fa-f]{6})', response, re.IGNORECASE)
        secondary_match = re.search(r'SECONDARY:\s*(#[0-9A-Fa-f]{6})', response, re.IGNORECASE)
        accent_match = re.search(r'ACCENT:\s*(#[0-9A-Fa-f]{6})', response, re.IGNORECASE)

        if primary_match:
            primary = primary_match.group(1)
        elif len(colors) >= 1:
            primary = colors[0]

        if secondary_match:
            secondary = secondary_match.group(1)
        elif len(colors) >= 2:
            secondary = colors[1]

        if accent_match:
            accent = accent_match.group(1)
        elif len(colors) >= 3:
            accent = colors[2]

        return {
            "primary": primary,
            "secondary": secondary,
            "accent": accent
        }

    def generate_artwork(self, title: str, artist: str, year: int, medium: str,
                        skip_ascii: bool = False) -> Dict:
        """Generate complete artwork object."""
        # Generate ID from title
        artwork_id = re.sub(r'[^a-z0-9-]', '', title.lower().replace(' ', '-').replace('_', '-'))

        print(f"\n🎨 Generating: {title}")
        print(f"   Artist: {artist} | Year: {year} | Medium: {medium}")

        # Generate descriptions
        print("   📝 Generating descriptions...")
        descriptions = self.generate_descriptions(title, artist, year, medium)

        # Generate ASCII art
        if skip_ascii:
            print("   ⏭️  Skipping ASCII art generation")
            ascii_art = {
                "lines": ["[ASCII art placeholder - add manually]"],
                "width": 40,
                "height": 1,
                "colorMap": []
            }
        else:
            print("   🖼️  Generating ASCII art...")
            ascii_art = self.generate_ascii_art(title, artist, year, medium)

        # Generate palette
        print("   🎨 Generating color palette...")
        palette = self.generate_palette(title, artist, year, medium)

        artwork = {
            "id": artwork_id,
            "title": title,
            "artist": artist,
            "year": year,
            "medium": medium,
            "summary": descriptions["summary"],
            "description": descriptions["description"],
            "ascii": ascii_art,
            "palette": palette
        }

        print(f"   ✅ Generated artwork: {artwork_id}")
        return artwork


def load_schema(schema_path: Path) -> Dict:
    """Load JSON schema from file."""
    with open(schema_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def validate_artwork(artwork: Dict, schema: Dict) -> bool:
    """Validate artwork against schema."""
    try:
        # Create resolver to handle $refs
        from jsonschema import RefResolver
        resolver = RefResolver.from_schema(schema)

        # Get the Artwork schema
        artwork_schema = schema['$defs']['Artwork']

        # Validate with resolver to handle $refs
        jsonschema.validate(instance=artwork, schema=artwork_schema, resolver=resolver)
        return True
    except jsonschema.ValidationError as e:
        print(f"❌ Validation failed for {artwork.get('id', 'unknown')}: {e.message}", file=sys.stderr)
        return False


def read_input_csv(csv_path: Path) -> List[Dict]:
    """Read artwork metadata from CSV."""
    artworks = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Validate required fields
            if not all(k in row for k in ['title', 'artist', 'year', 'medium']):
                print(f"⚠️  Skipping row with missing fields: {row}", file=sys.stderr)
                continue

            # Validate medium
            if row['medium'] not in config.VALID_MEDIUMS:
                print(f"⚠️  Invalid medium '{row['medium']}' for {row['title']}", file=sys.stderr)
                continue

            try:
                row['year'] = int(row['year'])
            except ValueError:
                print(f"⚠️  Invalid year for {row['title']}: {row['year']}", file=sys.stderr)
                continue

            artworks.append(row)

    return artworks


def main():
    parser = argparse.ArgumentParser(
        description="Generate artwork data using LM Studio API"
    )
    parser.add_argument("input_csv", type=Path, help="Input CSV file with artwork metadata")
    parser.add_argument("output_json", type=Path, nargs='?', help="Output JSON file (optional)")
    parser.add_argument("--dry-run", action="store_true", help="Preview without generating")
    parser.add_argument("--skip-ascii", action="store_true", help="Skip ASCII art generation")
    parser.add_argument("--temperature", type=float, default=config.DEFAULT_TEMPERATURE,
                       help="LLM temperature (0.0-2.0)")
    parser.add_argument("--base-url", default=config.LM_STUDIO_BASE_URL,
                       help="LM Studio API base URL")
    parser.add_argument("--model", default=config.MODEL_NAME,
                       help="Model name in LM Studio")

    args = parser.parse_args()

    # Validate input file
    if not args.input_csv.exists():
        print(f"❌ Input file not found: {args.input_csv}", file=sys.stderr)
        return 1

    # Load schema
    schema_path = Path(__file__).parent / config.SCHEMA_PATH
    if not schema_path.exists():
        print(f"❌ Schema file not found: {schema_path}", file=sys.stderr)
        return 1

    schema = load_schema(schema_path)

    # Read input
    print(f"📖 Reading input from {args.input_csv}")
    input_artworks = read_input_csv(args.input_csv)
    print(f"   Found {len(input_artworks)} artwork(s) to generate")

    if args.dry_run:
        print("\n🔍 DRY RUN - No generation will occur")
        for artwork in input_artworks:
            print(f"   - {artwork['title']} by {artwork['artist']} ({artwork['year']})")
        return 0

    # Initialize generator
    print(f"\n🚀 Connecting to LM Studio at {args.base_url}")
    print(f"   Model: {args.model}")
    print(f"   Temperature: {args.temperature}")

    generator = ArtworkGenerator(
        base_url=args.base_url,
        model=args.model,
        temperature=args.temperature
    )

    # Generate artworks
    generated_artworks = []
    failed_artworks = []

    for input_data in input_artworks:
        try:
            artwork = generator.generate_artwork(
                title=input_data['title'],
                artist=input_data['artist'],
                year=input_data['year'],
                medium=input_data['medium'],
                skip_ascii=args.skip_ascii
            )

            # Validate
            if validate_artwork(artwork, schema):
                generated_artworks.append(artwork)
            else:
                failed_artworks.append(artwork)

        except Exception as e:
            print(f"❌ Failed to generate {input_data['title']}: {e}", file=sys.stderr)
            failed_artworks.append(input_data)

    # Output results
    print(f"\n📊 Generation complete:")
    print(f"   ✅ Success: {len(generated_artworks)}")
    print(f"   ❌ Failed: {len(failed_artworks)}")

    if generated_artworks:
        if args.output_json:
            with open(args.output_json, 'w', encoding='utf-8') as f:
                json.dump(generated_artworks, f, indent=2, ensure_ascii=False)
            print(f"\n💾 Saved to {args.output_json}")
        else:
            print("\n📄 Generated JSON:")
            print(json.dumps(generated_artworks, indent=2, ensure_ascii=False))

    return 0 if not failed_artworks else 1


if __name__ == "__main__":
    sys.exit(main())
