const LOGIN_USERNAME_KEY = "loginUsername";

export function saveLoginUsername(username: string) {
  localStorage.setItem(LOGIN_USERNAME_KEY, username);
}

export function getLoginUsername() {
  return typeof window === "undefined" ? "" : localStorage.getItem(LOGIN_USERNAME_KEY) ?? "";
}

export function clearLoginUsername() {
  localStorage.removeItem(LOGIN_USERNAME_KEY);
}
