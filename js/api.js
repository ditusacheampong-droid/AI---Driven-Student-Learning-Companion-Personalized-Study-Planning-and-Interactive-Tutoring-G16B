/**
 * api.js — CSRF-Aware Fetch Helper
 * ============================================================
 * Provides a drop-in replacement for fetch() that automatically:
 *   1. Fetches (and caches) the CSRF token from the server once.
 *   2. Attaches it as an X-CSRF-Token header on every
 *      POST / PUT / DELETE / PATCH request.
 *   3. Re-fetches the token transparently if the server returns 403.
 *
 * Usage (replaces native fetch everywhere):
 *   const data = await api.get('php/api/progress.php');
 *   const data = await api.post('php/api/progress.php?action=save_quiz', body);
 *   const data = await api.put('php/api/study-sets.php', body);
 *   const data = await api.del('php/api/study-sets.php?id=5');
 *
 * Or use the low-level wrapper for FormData uploads (no Content-Type override):
 *   const data = await api.upload('php/api/files.php', formData);
 *
 * All methods return the parsed JSON object (throws on network error).
 * ============================================================
 */

const api = (() => {
  const TOKEN_ENDPOINT = 'php/api/csrf_token.php';
  let _token = null;
  let _fetchingToken = null; // deduplicate concurrent requests

  // ── Internal: get (or fetch) the CSRF token ─────────────────
  async function _getToken(force = false) {
    if (_token && !force) return _token;

    // Deduplicate: if another call is already fetching, wait for it
    if (_fetchingToken) return _fetchingToken;

    _fetchingToken = fetch(TOKEN_ENDPOINT, { credentials: 'same-origin' })
      .then(r => r.json())
      .then(d => {
        _token = d.token || null;
        _fetchingToken = null;
        return _token;
      })
      .catch(() => {
        _fetchingToken = null;
        return null;
      });

    return _fetchingToken;
  }

  // ── Internal: execute a fetch with CSRF header ──────────────
  async function _request(url, options = {}, retried = false) {
    const method = (options.method || 'GET').toUpperCase();
    const mutates = ['POST', 'PUT', 'DELETE', 'PATCH'].includes(method);

    if (mutates) {
      const token = await _getToken();
      options.headers = options.headers || {};
      if (token) options.headers['X-CSRF-Token'] = token;
    }

    // Always send cookies (same-origin sessions)
    options.credentials = 'same-origin';

    const response = await fetch(url, options);

    // On 403 try once more with a fresh token (handles token rotation)
    if (response.status === 403 && mutates && !retried) {
      _token = null;
      return _request(url, options, true);
    }

    return response.json();
  }

  // ── Public API ───────────────────────────────────────────────
  return {
    /** GET — read-only, no CSRF needed */
    get(url) {
      return _request(url, { method: 'GET' });
    },

    /** POST with JSON body */
    post(url, body = {}) {
      return _request(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
    },

    /** PUT with JSON body */
    put(url, body = {}) {
      return _request(url, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
    },

    /** DELETE (id usually in query string) */
    del(url) {
      return _request(url, { method: 'DELETE' });
    },

    /** POST with FormData — browser sets the correct multipart boundary */
    upload(url, formData) {
      return _request(url, {
        method: 'POST',
        // No Content-Type header — browser sets it with boundary automatically
        body: formData
      });
    },

    /** Pre-warm the token cache (call once on DOMContentLoaded) */
    warmup() {
      return _getToken();
    }
  };
})();
