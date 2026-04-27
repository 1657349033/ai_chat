const DEFAULT_BASE_URL = 'http://127.0.0.1:8000';
const DEFAULT_CHAT_PATH = '/chat';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.trim() || DEFAULT_BASE_URL;

export const CHAT_ENDPOINT =
  import.meta.env.VITE_CHAT_ENDPOINT?.trim() || `${API_BASE_URL}${DEFAULT_CHAT_PATH}`;
