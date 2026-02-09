# Quick Start Guide

Get generating artwork in 3 minutes.

## Step 1: Start LM Studio

1. Open **LM Studio**
2. Load your model (e.g., **gemma-3-4b**)
3. Go to **Server** tab
4. Click **Start Server**
5. Note the endpoint (usually `http://localhost:1234/v1`)

## Step 2: Install Dependencies

```bash
cd artwork-gallery/tools
pip install -r requirements.txt
```

## Step 3: Test the Connection

```bash
python generate_artworks.py input_example.csv --dry-run
```

You should see:
```
📖 Reading input from input_example.csv
   Found 3 artwork(s) to generate
🔍 DRY RUN - No generation will occur
```

## Step 4: Generate Your First Artwork

```bash
python generate_artworks.py input_example.csv output.json
```

This will:
- Generate descriptions, ASCII art, and color palettes for 3 example artworks
- Save them to `output.json`
- Validate against the gallery schema

## Step 5: Review and Merge

```bash
# View the generated JSON
cat output.json

# Or open it in your editor
code output.json
```

Then:
1. Open [../data/artworks.json](../data/artworks.json)
2. Copy the generated artwork objects
3. Paste them into the `artworks` array
4. Reload [../index.html](../index.html) to see your new artworks!

## Create Your Own Artworks

1. Create a new CSV file:
   ```csv
   title,artist,year,medium
   Mona Lisa,Leonardo da Vinci,1503,painting
   David,Michelangelo,1504,sculpture
   ```

2. Generate:
   ```bash
   python generate_artworks.py my_artworks.csv my_output.json
   ```

3. Review and merge as above!

## Tips

- **ASCII art quality varies**: Start with `--skip-ascii` to generate descriptions only
- **Adjust temperature**: Lower (0.3) = more consistent, higher (0.9) = more creative
- **Model matters**: Larger models (7B+) produce better results
- **Review before merging**: Always check generated content for accuracy

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "Connection refused" | Start LM Studio server |
| "Model not found" | Check model name in `config.py` |
| "Summary too short/long" | Regenerate or edit manually |
| "Invalid hex color" | Fix in output.json before merging |

## Next Steps

- Edit [config.py](config.py) to customize settings
- Modify prompt templates in [generate_artworks.py](generate_artworks.py)
- Check [README.md](README.md) for advanced options
