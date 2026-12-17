/**
 * Where the JWT lives.
 *
 * The token is kept in memory and mirrored to sessionStorage so a page refresh
 * doesn't log you out, while closing the tab does. Trade-off: any script that
 * runs on the page (XSS) could read sessionStorage. For production, a safer
 * setup is a short-lived access token in memory only, plus a refresh token in
 * an httpOnly, SameSite cookie (with CSRF protection).
 */

const STORAGE_KEY = "wallet.access_token";

type Listener = (token: string | null) => void;
const listeners = new Set<Listener>();

/** Expiry time in ms from the JWT's `exp` claim, or null if unreadable. */
export function getTokenExpiry(token: string): number | null {
  try {
    const part = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const payload = JSON.parse(atob(part)) as { exp?: unknown };
    return typeof payload.exp === "number" ? payload.exp * 1000 : null;
  } catch {
    return null;
  }
}

function isUsable(token: string): boolean {
  const expiry = getTokenExpiry(token);
  return expiry !== null && expiry > Date.now();
}

function readStored(): string | null {
  try {
    const stored = sessionStorage.getItem(STORAGE_KEY);
    return stored && isUsable(stored) ? stored : null;
  } catch {
    return null;
  }
}

let token: string | null = readStored();

export const tokenStore = {
  get(): string | null {
    return token;
  },

  set(next: string | null): void {
    token = next;
    try {
      if (next) sessionStorage.setItem(STORAGE_KEY, next);
      else sessionStorage.removeItem(STORAGE_KEY);
    } catch {
      // Storage can be unavailable (private mode); memory still works.
    }
    listeners.forEach((listener) => listener(next));
  },

  subscribe(listener: Listener): () => void {
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  },
};
