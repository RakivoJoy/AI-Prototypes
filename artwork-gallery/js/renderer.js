/**
 * renderer.js
 * Pure functions that turn artwork data into DOM elements.
 * Zero side-effects — only creates and returns nodes.
 */

/**
 * Sanitize a string for safe insertion into HTML.
 * @param {string} str
 * @returns {string}
 */
function esc(str) {
  const el = document.createElement('span');
  el.textContent = str;
  return el.innerHTML;
}

/**
 * Create the ASCII art frame element.
 * @param {object} ascii
 * @param {string} ascii.lines[]
 * @param {number} ascii.width
 * @param {number} ascii.height
 * @returns {HTMLElement}
 */
export function renderAsciiFrame(ascii) {
  const frame = document.createElement('div');
  frame.className = 'ascii-frame';

  const label = document.createElement('span');
  label.className = 'ascii-frame__label';
  label.textContent = `${ascii.width}×${ascii.height}`;

  const pre = document.createElement('pre');
  pre.className = 'ascii-frame__art';
  pre.setAttribute('aria-label', 'ASCII art representation of the artwork');
  pre.textContent = ascii.lines.join('\n');

  frame.append(label, pre);
  return frame;
}

/**
 * Create the color palette swatches.
 * @param {object} palette
 * @returns {HTMLElement}
 */
export function renderPalette(palette) {
  const container = document.createElement('div');
  container.className = 'artwork-palette';

  for (const [name, color] of Object.entries(palette)) {
    const swatch = document.createElement('span');
    swatch.className = 'artwork-palette__swatch';
    swatch.style.background = color;
    swatch.title = `${name}: ${color}`;
    container.appendChild(swatch);
  }

  return container;
}

/**
 * Create the metadata tags (medium + year).
 * @param {string} medium
 * @param {number} year
 * @returns {HTMLElement}
 */
export function renderMetaTags(medium, year) {
  const container = document.createElement('div');
  container.className = 'artwork-meta';

  const mediumTag = document.createElement('span');
  mediumTag.className = 'artwork-meta__tag artwork-meta__tag--medium';
  mediumTag.textContent = medium;

  const yearTag = document.createElement('span');
  yearTag.className = 'artwork-meta__tag artwork-meta__tag--year';
  yearTag.textContent = year < 0 ? `${Math.abs(year)} BCE` : `${year} CE`;

  container.append(mediumTag, yearTag);
  return container;
}

/**
 * Create a full artwork card element.
 * @param {object} artwork - A single artwork object conforming to the schema
 * @returns {HTMLElement}
 */
export function renderArtworkCard(artwork) {
  const card = document.createElement('article');
  card.className = 'artwork-card reveal';
  card.dataset.id = artwork.id;

  // Apply per-card color palette as CSS custom properties
  card.style.setProperty('--card-primary', artwork.palette.primary);
  card.style.setProperty('--card-secondary', artwork.palette.secondary);
  card.style.setProperty('--card-accent', artwork.palette.accent);

  // ASCII frame
  const asciiFrame = renderAsciiFrame(artwork.ascii);

  // Details column
  const details = document.createElement('div');
  details.className = 'artwork-details';

  const title = document.createElement('h2');
  title.className = 'artwork-details__title';
  title.textContent = artwork.title;

  const artist = document.createElement('p');
  artist.className = 'artwork-details__artist';
  artist.innerHTML = `by <span>${esc(artwork.artist)}</span>`;

  const meta = renderMetaTags(artwork.medium, artwork.year);

  const summary = document.createElement('p');
  summary.className = 'artwork-details__summary';
  summary.textContent = artwork.summary;

  const palette = renderPalette(artwork.palette);

  const expand = document.createElement('span');
  expand.className = 'artwork-details__expand';
  expand.innerHTML = `Read full description <span class="artwork-details__expand-arrow">&rarr;</span>`;

  details.append(title, artist, meta, summary, palette, expand);

  card.append(asciiFrame, details);
  return card;
}

/**
 * Render the full gallery grid.
 * @param {object[]} artworks
 * @param {HTMLElement} container
 */
export function renderGallery(artworks, container) {
  const fragment = document.createDocumentFragment();
  artworks.forEach((artwork) => {
    fragment.appendChild(renderArtworkCard(artwork));
  });
  container.appendChild(fragment);
}

/**
 * Populate the gallery header from meta data.
 * @param {object} meta
 * @param {HTMLElement} headerEl
 */
export function renderHeader(meta, headerEl) {
  const title = headerEl.querySelector('.gallery-header__title');
  const curator = headerEl.querySelector('.gallery-header__curator');
  const desc = headerEl.querySelector('.gallery-header__description');

  if (title) title.textContent = meta.name;
  if (curator) curator.textContent = `Curated by ${meta.curator}`;
  if (desc) desc.textContent = meta.description;
}
