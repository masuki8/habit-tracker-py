const API_BASE_URL = "/api";

type ApiFetchOptions = RequestInit & {
  token?: string;
};

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly code?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
  const { token, headers, ...requestOptions } = options;
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  const requestHeaders = new Headers(headers);

  if (!requestHeaders.has("Accept")) {
    requestHeaders.set("Accept", "application/json");
  }
  if (requestOptions.body && !requestHeaders.has("Content-Type")) {
    requestHeaders.set("Content-Type", "application/json");
  }
  if (token) {
    requestHeaders.set("Authorization", `Token ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${normalizedPath}`, {
    ...requestOptions,
    headers: requestHeaders,
  });

  if (!response.ok) {
    const fallbackMessage = `API request failed (${response.status})`;
    const contentType = response.headers.get("Content-Type")?.toLowerCase();
    if (contentType?.includes("text/html") || contentType?.includes("application/xhtml+xml")) {
      throw new ApiError(response.status, fallbackMessage);
    }
    const responseBody = await response.text();
    const errorBody = parseErrorBody(responseBody);
    throw new ApiError(
      response.status,
      errorBody.message || fallbackMessage,
      errorBody.code,
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

function parseErrorBody(responseBody: string): { code?: string; message: string } {
  if (!responseBody) return { message: "" };

  try {
    const parsed = JSON.parse(responseBody) as {
      code?: string;
      message?: string;
      detail?: string;
      [field: string]: unknown;
    };
    const validationMessages = Object.values(parsed).flat().filter(
      (value): value is string => typeof value === "string",
    );
    return {
      code: parsed.code,
      message: parsed.message ?? parsed.detail ?? validationMessages.join(" "),
    };
  } catch {
    return { message: responseBody };
  }
}
