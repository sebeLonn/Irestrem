// JSON requests. Failures throw an ApiError whose key i18n.js can translate.

export class ApiError extends Error {
  constructor(status, key) {
    super(key);
    this.status = status;
    this.key = key;
  }
}

export async function api(method, path, body, token) {
  const headers = {};
  if (method !== 'GET') headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: method === 'GET' ? undefined : JSON.stringify(body ?? {}),
      signal: AbortSignal.timeout(8000),
    });
  } catch {
    throw new ApiError(0, 'network');
  }
  const answer = await response.json().catch(() => ({}));
  if (!response.ok) throw new ApiError(response.status, answer.error ?? (response.status >= 500 ? 'network' : 'other'));
  return answer;
}
