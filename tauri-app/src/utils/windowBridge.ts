import { getCurrentWindow } from "@tauri-apps/api/window";

export function isTauriEnv(): boolean {
  return typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;
}

export async function isWindowMaximized(): Promise<boolean> {
  if (!isTauriEnv()) return false;
  try {
    return await getCurrentWindow().isMaximized();
  } catch {
    return false;
  }
}

export async function minimizeWindow(): Promise<void> {
  if (!isTauriEnv()) return;
  try {
    await getCurrentWindow().minimize();
  } catch {
    /* ignore in preview */
  }
}

export async function toggleMaximizeWindow(): Promise<void> {
  if (!isTauriEnv()) return;
  try {
    await getCurrentWindow().toggleMaximize();
  } catch {
    /* ignore in preview */
  }
}

export async function closeWindow(): Promise<void> {
  if (!isTauriEnv()) return;
  try {
    await getCurrentWindow().close();
  } catch {
    /* ignore in preview */
  }
}

export async function onWindowResized(cb: () => void): Promise<() => void> {
  if (!isTauriEnv()) return () => {};
  try {
    return await getCurrentWindow().onResized(() => cb());
  } catch {
    return () => {};
  }
}
