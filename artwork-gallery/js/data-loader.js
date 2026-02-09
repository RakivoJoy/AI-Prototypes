/**
 * data-loader.js
 * Fetches gallery data and schema, then validates the data.
 */
import { SchemaValidator } from './schema-validator.js';

/**
 * @typedef {import('./types').GalleryData} GalleryData
 */

/**
 * Load and validate gallery data.
 * @param {string} dataUrl   - URL to the artworks JSON file
 * @param {string} schemaUrl - URL to the JSON Schema file
 * @returns {Promise<GalleryData>}
 */
export async function loadGalleryData(dataUrl, schemaUrl) {
  const [dataRes, schemaRes] = await Promise.all([
    fetch(dataUrl),
    fetch(schemaUrl),
  ]);

  if (!dataRes.ok) {
    throw new Error(`Failed to load artwork data: ${dataRes.status} ${dataRes.statusText}`);
  }
  if (!schemaRes.ok) {
    throw new Error(`Failed to load schema: ${schemaRes.status} ${schemaRes.statusText}`);
  }

  const data = await dataRes.json();
  const schema = await schemaRes.json();

  const validator = new SchemaValidator(schema);
  const result = validator.validate(data);

  if (!result.valid) {
    console.warn('[Gallery] Schema validation errors:');
    result.errors.forEach((e) => console.warn('  •', e));
    throw new Error(
      `Artwork data failed schema validation with ${result.errors.length} error(s). Check console for details.`
    );
  }

  console.info('[Gallery] Data loaded and validated successfully.');
  return data;
}
