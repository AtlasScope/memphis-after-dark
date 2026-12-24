/** What this browser remembers between visits. Storage may be blocked or full: then nothing is remembered, silently. */
const PREFIX = 'mad.'

function store(): Storage | null {
  try {
    return window.localStorage
  } catch {
    return null
  }
}

export function recall(key: string): string | null {
  try {
    return store()?.getItem(PREFIX + key) ?? null
  } catch {
    return null
  }
}

export function remember(key: string, value: string | null): void {
  try {
    if (value === null) store()?.removeItem(PREFIX + key)
    else store()?.setItem(PREFIX + key, value)
  } catch {
    // Private windows may refuse to write.
  }
}
