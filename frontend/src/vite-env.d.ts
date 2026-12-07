/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** `local` (default) serves generated fixtures; `api` targets the Phase 8 FastAPI backend. */
  readonly VITE_DATA_SOURCE?: 'local' | 'api';
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
