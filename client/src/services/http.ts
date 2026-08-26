import type { ApiResponse } from '@caregate/shared';

const TOKEN_KEY = 'caregate_token';
export const UNAUTHORIZED_EVENT = 'caregate:unauthorized';

function apiBase(): string {
  const origin = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '');
  return origin ? `${origin}/api` : '/api';
}

function errorMessage(data: unknown, fallback: string): string {
  if (!data || typeof data !== 'object') return fallback;
  const record = data as { error?: unknown; detail?: unknown; message?: unknown };
  if (typeof record.error === 'string' && record.error) return record.error;
  if (typeof record.detail === 'string' && record.detail) return record.detail;
  if (typeof record.message === 'string' && record.message) return record.message;
  return fallback;
}

function isPublicAuthPath(path: string): boolean {
  return path.startsWith('/auth/login') || path.startsWith('/auth/register');
}

class HttpClient {
  setToken(token: string | null) {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  }

  getToken(): string | null {
    return localStorage.getItem(TOKEN_KEY);
  }

  private clearExpiredSession(path: string, status: number) {
    if (status !== 401 || isPublicAuthPath(path)) return;
    this.setToken(null);
    window.dispatchEvent(new Event(UNAUTHORIZED_EVENT));
  }

  private async request<T>(endpoint: string, options: RequestInit = {}, jsonBody = true): Promise<ApiResponse<T>> {
    const headers: Record<string, string> = {
      ...(options.headers as Record<string, string> | undefined),
    };
    if (jsonBody && options.body) {
      headers['Content-Type'] = 'application/json';
    }

    const token = this.getToken();
    if (token) {
      const raw = token.replace(/^Bearer\s+/i, '');
      headers.Authorization = `Bearer ${raw}`;
    }

    const path = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
    let response: Response;
    try {
      response = await fetch(`${apiBase()}${path}`, {
        ...options,
        headers,
      });
    } catch {
      throw new Error(
        `Cannot reach the CareGate API at ${apiBase()}. Confirm FastAPI is running.`,
      );
    }

    const data = (await response.json().catch(() => ({}))) as ApiResponse<T>;
    if (!response.ok) {
      this.clearExpiredSession(path, response.status);
      throw new Error(errorMessage(data, `Request failed (${response.status})`));
    }
    return data;
  }

  get<T>(endpoint: string) {
    return this.request<T>(endpoint, { method: 'GET' }, false);
  }

  post<T>(endpoint: string, body?: unknown) {
    return this.request<T>(endpoint, {
      method: 'POST',
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  postForm<T>(endpoint: string, body: FormData) {
    return this.request<T>(
      endpoint,
      {
        method: 'POST',
        body,
      },
      false,
    );
  }

  async getBlob(endpoint: string): Promise<Blob> {
    const headers: Record<string, string> = {};
    const token = this.getToken();
    if (token) {
      const raw = token.replace(/^Bearer\s+/i, '');
      headers.Authorization = `Bearer ${raw}`;
    }
    const path = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
    const response = await fetch(`${apiBase()}${path}`, { headers });
    if (!response.ok) {
      this.clearExpiredSession(path, response.status);
      const data = await response.json().catch(() => ({}));
      throw new Error(errorMessage(data, `Download failed (${response.status})`));
    }
    return response.blob();
  }

  patch<T>(endpoint: string, body?: unknown) {
    return this.request<T>(endpoint, {
      method: 'PATCH',
      body: body ? JSON.stringify(body) : undefined,
    });
  }
}

export const http = new HttpClient();
