const ACCESS_TOKEN_KEY = "token";

export function saveSession(token: string) {
  localStorage.setItem(ACCESS_TOKEN_KEY, token);
}

export function clearSession() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
}

export function hasValidSession() {
  const token = localStorage.getItem(ACCESS_TOKEN_KEY);

  return Boolean(token);
}

export function getAccessToken() {
  if (!hasValidSession()) return null;
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function requireAccessToken() {
  const token = getAccessToken();
  if (!token) {
    throw new Error("認証情報を取得できませんでした。")
  }
  return token;
}
