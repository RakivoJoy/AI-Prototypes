/**
 * app.js
 * Application entry point.
 * Wires together data loading, rendering, modal, and scroll reveal.
 */
import { loadGalleryData } from './data-loader.js';
import { renderGallery, renderHeader } from './renderer.js';
import { initModal, openModal } from './modal.js';
import { initScrollReveal } from './scroll-reveal.js';

const DATA_URL   = './data/artworks.json';
const SCHEMA_URL = './data/schema.json';

async function main() {
  const headerEl  = document.querySelector('.gallery-header');
  const gridEl    = document.querySelector('.artwork-grid');
  const overlayEl = document.querySelector('.modal-overlay');

  if (!gridEl || !overlayEl || !headerEl) {
    console.error('[Gallery] Missing required DOM elements.');
    return;
  }

  try {
    // Load & validate
    const data = await loadGalleryData(DATA_URL, SCHEMA_URL);
    const { meta, artworks } = data.gallery;

    // Render header
    renderHeader(meta, headerEl);

    // Render grid
    renderGallery(artworks, gridEl);

    // Modal
    initModal(overlayEl);

    // Wire up card clicks → modal
    gridEl.addEventListener('click', (e) => {
      const card = e.target.closest('.artwork-card');
      if (!card) return;
      const id = card.dataset.id;
      const artwork = artworks.find((a) => a.id === id);
      if (artwork) openModal(artwork);
    });

    // Scroll reveal (run after cards are in the DOM)
    requestAnimationFrame(() => {
      initScrollReveal();
    });

  } catch (err) {
    console.error('[Gallery]', err);
    gridEl.innerHTML = `
      <div style="text-align:center;padding:3rem;color:var(--color-text-muted);">
        <p style="font-size:1.2rem;margin-bottom:0.5rem;">Failed to load gallery</p>
        <p style="font-family:var(--font-mono);font-size:0.8rem;color:var(--color-text-dim);">${err.message}</p>
      </div>
    `;
  }
}

document.addEventListener('DOMContentLoaded', main);
