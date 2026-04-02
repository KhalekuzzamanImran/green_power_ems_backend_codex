const DEFAULT_BACKEND_URL = "http://127.0.0.1:8088";

export function getBackendBaseUrl() {
  return (
    process.env.API_BASE_URL ||
    process.env.NEXT_PUBLIC_API_BASE_URL ||
    DEFAULT_BACKEND_URL
  ).replace(/\/+$/, "");
}
