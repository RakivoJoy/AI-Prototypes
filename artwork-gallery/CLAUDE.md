# AI-Prototypes

Project-level instructions for Claude Code.

## Git Workflow — CRITICAL

**NEVER work directly on `main` branch.** Always use feature branches for development.

### Before Starting Any Work

1. **Check current branch:** `git branch --show-current`
2. **If on `main`, create a feature branch immediately:**
   ```bash
   git checkout -b feature/<descriptive-name>
   ```
3. **Branch naming conventions:**
   - `feature/<name>` — New features or enhancements
   - `fix/<name>` — Bug fixes
   - `refactor/<name>` — Code refactoring
   - `docs/<name>` — Documentation updates
   - `tool/<name>` — New tooling or scripts

### Development Workflow

1. Create feature branch: `git checkout -b feature/artwork-generator`
2. Make changes and commit regularly
3. Push feature branch: `git push -u origin feature/artwork-generator`
4. Create pull request when ready for review
5. Merge via PR (squash or merge commit)
6. Delete feature branch after merge

### Emergency Exception

Only commit directly to `main` if:
- Fixing critical production bug requiring immediate deployment
- User explicitly requests direct main branch commit
- **Always ask user first before committing to main**

## Repository Overview

A collection of self-contained web prototypes. Each prototype lives in its own directory with zero shared dependencies between projects.

## Active Projects

### `artwork-gallery/` — The ASCII Collection

An artwork gallery page that renders famous paintings as ASCII art with modern CSS. No images used anywhere.

**Run locally:** Serve with any static file server from the project root (e.g., `python3 -m http.server 8000` then open `localhost:8000/artwork-gallery/`). ES modules require a server — `file://` will not work.

#### Architecture

```
artwork-gallery/
├── index.html              # Shell — header, grid slot, modal, footer
├── css/
│   ├── base.css            # Reset, CSS custom properties, typography
│   ├── layout.css          # Page grid, header, footer, responsive breakpoints
│   ├── components.css      # Artwork card, ASCII frame, tags, modal, palette
│   └── animations.css      # Scroll reveal, entrance, glow pulse, scanlines
├── js/
│   ├── app.js              # Entry point — wires loader, renderer, modal, scroll
│   ├── schema-validator.js # Runtime JSON Schema validator (draft 2020-12 subset)
│   ├── data-loader.js      # Fetches artworks.json + schema.json, validates
│   ├── renderer.js         # Pure DOM builders (cards, ASCII frames, tags, palette)
│   ├── modal.js            # Detail overlay open/close, keyboard & backdrop dismiss
│   └── scroll-reveal.js    # IntersectionObserver reveal for .reveal elements
├── data/
│   ├── schema.json         # Strict JSON Schema (additionalProperties: false)
│   └── artworks.json       # Gallery data — 20 artworks conforming to schema
└── tools/
    ├── generate_artworks.py # LLM-powered batch artwork generator
    ├── config.py            # LM Studio API configuration
    ├── requirements.txt     # Python dependencies
    ├── README.md            # Full documentation
    ├── QUICKSTART.md        # 3-minute getting started guide
    └── input_example.csv    # Template for batch generation
```

#### Data Model (JSON Schema)

All artwork data is validated at runtime against `data/schema.json` (draft 2020-12). The schema enforces `additionalProperties: false` at every level.

| Type            | Required Fields                                                               |
|-----------------|-------------------------------------------------------------------------------|
| `GalleryMeta`   | `name`, `curator`, `description`                                              |
| `Artwork`       | `id`, `title`, `artist`, `year`, `medium`, `summary`, `description`, `ascii`, `palette` |
| `AsciiArt`      | `lines` (string[]), `width` (10-120), `height` (3-60)                         |
| `ColorPalette`  | `primary`, `secondary`, `accent` (hex `#RRGGBB`)                             |

**`medium` enum values:** `painting`, `sculpture`, `print`, `drawing`, `digital`, `mixed-media`, `photography`, `installation`

#### Adding a New Artwork

**Option 1: Manual Entry**

1. Edit `data/artworks.json` — append an object to `gallery.artworks[]`
2. Every field listed in the Artwork schema is **required**
3. `id` must be lowercase alphanumeric + hyphens only (`^[a-z0-9-]+$`)
4. `summary` is 10-200 chars; `description` is 50-2000 chars
5. ASCII art `lines` array must have at least 3 entries
6. `palette` colors drive per-card glow, accent text, and tag borders via CSS custom properties

**Option 2: LLM Generator Tool (Recommended)**

Use the batch generator in `tools/` to create artworks via local LLM (LM Studio):

```bash
cd artwork-gallery/tools

# Create input CSV with artwork metadata
echo "title,artist,year,medium
The Scream,Edvard Munch,1893,painting" > my_artworks.csv

# Generate with LM Studio
python generate_artworks.py my_artworks.csv output.json

# Review and merge into data/artworks.json
```

The generator creates complete artwork objects including:
- AI-generated descriptions and summaries
- ASCII art representations
- Color palettes extracted from the artwork's mood
- Full schema validation before output

See `tools/QUICKSTART.md` for detailed setup instructions.

The schema validator will reject malformed data at page load and log errors to the console.

#### CSS Conventions

- BEM-like naming: `.block__element--modifier`
- Per-card theming via inline CSS custom properties (`--card-primary`, `--card-secondary`, `--card-accent`)
- All spacing, colors, and transitions use `:root` custom properties defined in `base.css`
- `prefers-reduced-motion` is respected — all animations collapse to instant
- Dark theme only (background `#0a0a0f`)

#### JS Conventions

- ES modules (`type="module"`) — no bundler required
- Renderer functions are pure: they take data, return DOM nodes, produce no side-effects
- Event delegation on `.artwork-grid` for card clicks (not per-card listeners)
- Schema validation runs before any rendering; failures halt the gallery and display an error
