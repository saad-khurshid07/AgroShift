async function responseBody(response) {
  if (response.status === 204) return null;
  return response.json().catch(() => ({}));
}

export async function api(path, { method = 'GET', body, signal, stream = false } = {}) {
  const headers = { Accept: 'application/json' };
  if (method !== 'GET') {
    const csrf = await fetch('/api/v1/auth/csrf', { signal });
    if (!csrf.ok) throw new Error('Could not establish a secure session.');
    headers['X-CSRFToken'] = (await csrf.json()).csrf_token;
  }
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const response = await fetch('/api/v1' + path, {
    method, headers, signal, body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (stream && response.ok) {
    if (!response.headers.get('content-type')?.toLowerCase().startsWith('text/event-stream'))
      throw new Error('Unexpected assistant response.');
    return response.body;
  }
  const data = await responseBody(response);
  if (!response.ok) {
    const detail = Object.entries(data).find(([, value]) => Array.isArray(value));
    const error = new Error(detail ? detail[0] + ' · ' + detail[1].join(' ') :
      data.detail || data.code || 'Request failed.');
    error.status = response.status;
    throw error;
  }
  return data;
}
