/**
 * modal.js
 * Controls the artwork detail modal overlay.
 */
import { renderAsciiFrame, renderMetaTags, renderPalette } from './renderer.js';

/** @type {HTMLElement|null} */
let overlayEl = null;

/** @type {object|null} */
let currentArtwork = null;

/**
 * Initialize the modal system.
 * @param {HTMLElement} overlay - The .modal-overlay element
 */
export function initModal(overlay) {
  overlayEl = overlay;

  // Close button
  const closeBtn = overlay.querySelector('.modal__close');
  if (closeBtn) {
    closeBtn.addEventListener('click', closeModal);
  }

  // Click backdrop to close
  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) closeModal();
  });

  // Escape key
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && overlayEl?.classList.contains('is-active')) {
      closeModal();
    }
  });
}

/**
 * Open the modal with artwork details.
 * @param {object} artwork - Artwork object from the data
 */
export function openModal(artwork) {
  if (!overlayEl) return;
  currentArtwork = artwork;

  const modal = overlayEl.querySelector('.modal');
  if (!modal) return;

  // Set per-artwork palette
  modal.style.setProperty('--_primary', artwork.palette.primary);
  modal.style.setProperty('--_secondary', artwork.palette.secondary);
  modal.style.setProperty('--_accent', artwork.palette.accent);

  // Populate content
  const asciiSlot = modal.querySelector('.modal__ascii');
  const titleEl = modal.querySelector('.modal__title');
  const artistEl = modal.querySelector('.modal__artist');
  const descEl = modal.querySelector('.modal__description');
  const metaSlot = modal.querySelector('.modal__meta');

  if (asciiSlot) {
    asciiSlot.innerHTML = '';
    asciiSlot.appendChild(renderAsciiFrame(artwork.ascii, artwork.palette));
  }

  if (titleEl) titleEl.textContent = artwork.title;

  if (artistEl) {
    artistEl.innerHTML = '';
    const byText = document.createTextNode('by ');
    const nameSpan = document.createElement('span');
    nameSpan.textContent = artwork.artist;
    artistEl.append(byText, nameSpan);
  }

  if (descEl) descEl.textContent = artwork.description;

  if (metaSlot) {
    metaSlot.innerHTML = '';
    metaSlot.append(
      renderMetaTags(artwork.medium, artwork.year),
      renderPalette(artwork.palette)
    );
  }

  // Show
  overlayEl.classList.add('is-active');
  document.body.style.overflow = 'hidden';

  // Scroll modal content to top
  modal.scrollTop = 0;
}

/**
 * Close the modal.
 */
export function closeModal() {
  if (!overlayEl) return;
  overlayEl.classList.remove('is-active');
  document.body.style.overflow = '';
  currentArtwork = null;
}
