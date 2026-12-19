/**
 * Centralized API base URL, asset URL resolution, and session-token fetch helper.
 * Set VITE_API_URL in your .env file to override for staging/production.
 */
export const API_BASE = (import.meta.env.VITE_API_URL as string) || 'http://127.0.0.1:8000';

let _sessionToken: string | null = null;
let _tokenPromise: Promise<string | null> | null = null;

export class ApiError extends Error {
    constructor(
        message: string,
        public readonly status: number,
    ) {
        super(message);
        this.name = 'ApiError';
    }
}

export function getErrorMessage(error: unknown): string {
    if (error instanceof Error) return error.message;
    return typeof error === 'string' ? error : 'An unexpected error occurred.';
}

/**
 * Resolve relative backend asset paths (e.g. `/static/images/...`, `/static/videos/...`)
 * against API_BASE while leaving `data:` URIs and absolute `http(s):` URLs untouched.
 */
export function resolveAssetUrl(path?: string | null): string {
    if (!path) return '';
    const trimmed = path.trim();
    if (!trimmed) return '';
    if (trimmed.startsWith('data:') || trimmed.startsWith('http://') || trimmed.startsWith('https://')) {
        return trimmed;
    }
    const normalized = trimmed.startsWith('/') ? trimmed : `/${trimmed}`;
    return `${API_BASE}${normalized}`;
}

/**
 * Fetch and cache the per-session local CSRF/control token from the loopback backend.
 * Safe in local desktop/dev environments; returns null if backend is unreachable.
 */
export async function getSessionToken(): Promise<string | null> {
    if (_sessionToken) return _sessionToken;
    if (_tokenPromise) return _tokenPromise;

    _tokenPromise = (async () => {
        try {
            const resp = await fetch(`${API_BASE}/system/session-token`);
            if (resp.ok) {
                const data = await resp.json();
                if (typeof data?.token === 'string' && data.token.length > 0) {
                    _sessionToken = data.token;
                    return _sessionToken;
                }
            }
        } catch {
            // Backend may still be booting
        } finally {
            _tokenPromise = null;
        }
        return null;
    })();

    return _tokenPromise;
}

/**
 * Wrapper around `fetch` that automatically attaches `X-CineMatrix-Token`
 * on state-mutating requests (POST, PUT, PATCH, DELETE) and refreshes the token
 * once on HTTP 403 (e.g. after a backend restart, CRIT-04).
 */
export async function apiFetch(input: string, init: RequestInit = {}): Promise<Response> {
    const url = input.startsWith('http://') || input.startsWith('https://')
        ? input
        : `${API_BASE}${input.startsWith('/') ? input : `/${input}`}`;

    const method = (init.method || 'GET').toUpperCase();
    const isMutating = method !== 'GET' && method !== 'HEAD' && method !== 'OPTIONS';

    const sendOnce = async (): Promise<{ resp: Response; sentToken: boolean }> => {
        const headers = new Headers(init.headers || {});
        let sentToken = false;
        if (isMutating) {
            const token = await getSessionToken();
            if (token && !headers.has('X-CineMatrix-Token')) {
                headers.set('X-CineMatrix-Token', token);
                sentToken = true;
            }
        }
        const resp = await fetch(url, { ...init, headers });
        return { resp, sentToken };
    };

    const first = await sendOnce();
    if (first.resp.status === 403 && first.sentToken) {
        // Backend likely restarted with a fresh session control token — refresh & retry once.
        _sessionToken = null;
        const fresh = await getSessionToken();
        if (fresh) {
            const retryHeaders = new Headers(init.headers || {});
            retryHeaders.set('X-CineMatrix-Token', fresh);
            return fetch(url, { ...init, headers: retryHeaders });
        }
    }
    return first.resp;
}

export async function apiFetchJson<T>(input: string, init: RequestInit = {}): Promise<T> {
    const response = await apiFetch(input, init);
    if (!response.ok) {
        const bodyText = await response.text();
        let message = `Request failed (HTTP ${response.status})`;
        if (bodyText) {
            try {
                const body: unknown = JSON.parse(bodyText);
                if (typeof body === 'object' && body !== null && 'detail' in body && typeof body.detail === 'string') {
                    message = body.detail;
                } else {
                    message = bodyText;
                }
            } catch {
                message = bodyText;
            }
        }
        throw new ApiError(message, response.status);
    }
    return await response.json() as T;
}
