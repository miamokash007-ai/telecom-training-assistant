/**
 * api.js — Shared fetch wrapper for all backend API calls.
 * Automatically handles errors and shows user-friendly messages.
 */

const API = {
  BASE: '',  // same origin

  async post(endpoint, body) {
    const res = await fetch(`${this.BASE}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({ error: res.statusText }));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  },

  async upload(endpoint, formData) {
    const res = await fetch(`${this.BASE}${endpoint}`, {
      method: 'POST',
      body: formData,
    });
    const data = await res.json().catch(() => ({ error: res.statusText }));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  },

  async get(endpoint) {
    const res = await fetch(`${this.BASE}${endpoint}`);
    const data = await res.json().catch(() => ({ error: res.statusText }));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  },

  async delete(endpoint) {
    const res = await fetch(`${this.BASE}${endpoint}`, { method: 'DELETE' });
    const data = await res.json().catch(() => ({ error: res.statusText }));
    if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
    return data;
  },
};
