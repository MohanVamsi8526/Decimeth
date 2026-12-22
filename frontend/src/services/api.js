
export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);

    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

function getCookie(name) {
  const cookie = document.cookie
    .split('; ')
    .find((item) => item.startsWith(`${name}=`));

  return cookie
    ? decodeURIComponent(cookie.substring(name.length + 1))
    : null;
}

export async function apiRequest(
  endpoint,
  options = {}
) {

  const method = (options.method || 'GET').toUpperCase();

  const headers = {
    Accept: 'application/json',
    ...options.headers,
  };

  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }

  // Include the CSRF token for protected write requests.

  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {

    const csrfToken = getCookie('csrf_access_token');

    if (csrfToken) {
      headers['X-CSRF-TOKEN'] = csrfToken;
    }
  }

  let response;

  try {

    response = await fetch(endpoint, {
      method,
      headers,

      credentials: 'include',

      body:
        options.body !== undefined
          ? JSON.stringify(options.body)
          : undefined,

      signal: options.signal,
    });

  } catch (error) {

    if (error.name === 'AbortError') {
      throw error;
    }

    throw new ApiError(
      'Unable to connect to Decimeth. Ensure the Flask backend is running.',
      0
    );
  }

  const contentType =
    response.headers.get('content-type') || '';

  const data = contentType.includes('application/json')
    ? await response.json()
    : null;

  if (!response.ok) {

    throw new ApiError(
      data?.error ||
      data?.message ||
      data?.msg ||
      `Request failed (${response.status}).`,
      response.status,
      data
    );
  }

  return data;
}

/* Authentication API */

export const authAPI = {

  register: (data) =>
    apiRequest('/api/auth/register', {
      method: 'POST',
      body: data,
    }),

  login: (data) =>
    apiRequest('/api/auth/login', {
      method: 'POST',
      body: data,
    }),

  me: () =>
    apiRequest('/api/auth/me'),

  logout: () =>
    apiRequest('/api/auth/logout', {
      method: 'POST',
    }),

};
