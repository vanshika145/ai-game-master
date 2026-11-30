export class ApiError extends Error {
  constructor(message, { status = 0, isNetworkError = false, isUnavailable = false } = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.isNetworkError = isNetworkError;
    this.isUnavailable = isUnavailable;
  }
}

async function requestJson(path, options = {}) {
  let response;
  try {
    response = await fetch(path, {
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
      ...options,
    });
  } catch {
    throw new ApiError("Unable to reach the Game Master server.", {
      status: 0,
      isNetworkError: true,
      isUnavailable: true,
    });
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    if (response.status === 503) {
      throw new ApiError("The Game Master is temporarily unavailable.", {
        status: 503,
        isUnavailable: true,
      });
    }
    if (response.status === 404) {
      throw new ApiError("Your previous game session could not be found.", {
        status: 404,
      });
    }
    if (response.status === 400) {
      throw new ApiError("That command could not be processed. Please try rephrasing.", {
        status: 400,
      });
    }
    throw new ApiError("Something went wrong while communicating with the Game Master.", {
      status: response.status,
      isUnavailable: response.status >= 500,
    });
  }

  return data;
}

export async function checkHealth() {
  try {
    const data = await requestJson("/api/health", { method: "GET" });
    return Boolean(data?.ok);
  } catch {
    return false;
  }
}

export async function startNewGame(sessionId) {
  return requestJson("/api/new", {
    method: "POST",
    body: JSON.stringify({ session_id: sessionId }),
  });
}

export async function sendTurn(sessionId, input) {
  return requestJson("/api/turn", {
    method: "POST",
    body: JSON.stringify({ session_id: sessionId, input }),
  });
}
