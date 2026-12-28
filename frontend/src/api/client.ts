export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

const readCookie = (name: string) =>
  document.cookie.split('; ').find((c) => c.startsWith(`${name}=`))?.slice(name.length + 1);

/**
 * Proof that a request comes from this site: another site cannot read our cookies,
 * so it cannot copy the token into a header.
 */
async function csrfToken(): Promise<string> {
  if (!readCookie('csrftoken')) await fetch('/api/auth/csrf');
  return decodeURIComponent(readCookie('csrftoken') ?? '');
}

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const isForm = body instanceof FormData;
  const headers: Record<string, string> = {};
  let response: Response;
  try {
    if (method !== 'GET') headers['X-CSRFToken'] = await csrfToken();
    if (body && !isForm) headers['Content-Type'] = 'application/json'; // the browser sets it for forms
    response = await fetch(`/api${path}`, { method, headers, body: isForm ? body : body ? JSON.stringify(body) : undefined });
  } catch {
    throw new ApiError(0, 'Could not reach the server. Check your connection and try again.');
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, data?.detail ?? 'Something went wrong. Please try again.');
  return data as T;
}
