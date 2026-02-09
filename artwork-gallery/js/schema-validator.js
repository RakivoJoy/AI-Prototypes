/**
 * schema-validator.js
 * Lightweight JSON Schema validator (draft 2020-12 subset).
 * Validates artwork data against the gallery schema at runtime.
 */
export class SchemaValidator {
  /** @param {object} schema - JSON Schema object */
  constructor(schema) {
    this.schema = schema;
    this.errors = [];
  }

  /**
   * Validate data against the loaded schema.
   * @param {*} data
   * @returns {{ valid: boolean, errors: string[] }}
   */
  validate(data) {
    this.errors = [];
    this._validate(data, this.schema, '#');
    return { valid: this.errors.length === 0, errors: [...this.errors] };
  }

  /** @private */
  _validate(data, schema, path) {
    if (!schema || typeof schema !== 'object') return;

    // Resolve $ref
    if (schema.$ref) {
      const resolved = this._resolveRef(schema.$ref);
      if (resolved) {
        this._validate(data, resolved, path);
      } else {
        this.errors.push(`${path}: unresolved $ref "${schema.$ref}"`);
      }
      return;
    }

    // Type check
    if (schema.type) {
      if (!this._checkType(data, schema.type, path)) return;
    }

    // Enum
    if (schema.enum && !schema.enum.includes(data)) {
      this.errors.push(`${path}: value must be one of [${schema.enum.join(', ')}], got "${data}"`);
    }

    // String constraints
    if (schema.type === 'string' && typeof data === 'string') {
      if (schema.minLength !== undefined && data.length < schema.minLength) {
        this.errors.push(`${path}: string length ${data.length} < minLength ${schema.minLength}`);
      }
      if (schema.maxLength !== undefined && data.length > schema.maxLength) {
        this.errors.push(`${path}: string length ${data.length} > maxLength ${schema.maxLength}`);
      }
      if (schema.pattern) {
        const re = new RegExp(schema.pattern);
        if (!re.test(data)) {
          this.errors.push(`${path}: string does not match pattern "${schema.pattern}"`);
        }
      }
    }

    // Number constraints
    if ((schema.type === 'integer' || schema.type === 'number') && typeof data === 'number') {
      if (schema.minimum !== undefined && data < schema.minimum) {
        this.errors.push(`${path}: ${data} < minimum ${schema.minimum}`);
      }
      if (schema.maximum !== undefined && data > schema.maximum) {
        this.errors.push(`${path}: ${data} > maximum ${schema.maximum}`);
      }
    }

    // Object constraints
    if (schema.type === 'object' && typeof data === 'object' && data !== null) {
      // Required
      if (schema.required) {
        for (const key of schema.required) {
          if (!(key in data)) {
            this.errors.push(`${path}: missing required property "${key}"`);
          }
        }
      }
      // additionalProperties
      if (schema.additionalProperties === false && schema.properties) {
        for (const key of Object.keys(data)) {
          if (!(key in schema.properties)) {
            this.errors.push(`${path}: unexpected property "${key}"`);
          }
        }
      }
      // Validate each property
      if (schema.properties) {
        for (const [key, propSchema] of Object.entries(schema.properties)) {
          if (key in data) {
            this._validate(data[key], propSchema, `${path}/${key}`);
          }
        }
      }
    }

    // Array constraints
    if (schema.type === 'array' && Array.isArray(data)) {
      if (schema.minItems !== undefined && data.length < schema.minItems) {
        this.errors.push(`${path}: array length ${data.length} < minItems ${schema.minItems}`);
      }
      if (schema.items) {
        data.forEach((item, i) => {
          this._validate(item, schema.items, `${path}[${i}]`);
        });
      }
    }
  }

  /** @private */
  _checkType(data, type, path) {
    let ok = false;
    switch (type) {
      case 'string':  ok = typeof data === 'string'; break;
      case 'number':  ok = typeof data === 'number' && !Number.isNaN(data); break;
      case 'integer': ok = Number.isInteger(data); break;
      case 'boolean': ok = typeof data === 'boolean'; break;
      case 'object':  ok = typeof data === 'object' && data !== null && !Array.isArray(data); break;
      case 'array':   ok = Array.isArray(data); break;
      case 'null':    ok = data === null; break;
      default:        ok = true;
    }
    if (!ok) {
      this.errors.push(`${path}: expected type "${type}", got ${Array.isArray(data) ? 'array' : typeof data}`);
    }
    return ok;
  }

  /** @private */
  _resolveRef(ref) {
    if (!ref.startsWith('#/')) return null;
    const parts = ref.slice(2).split('/');
    let node = this.schema;
    for (const part of parts) {
      node = node?.[part];
      if (node === undefined) return null;
    }
    return node;
  }
}
