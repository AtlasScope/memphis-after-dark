const told = new Set<string>()

/**
 * Asks another part of the city. If the answer fails, whoever asked goes on with a plain one and the console hears
 * of it once: a fault in one system must not take the desk along.
 */
export function guard<T>(what: string, ask: () => T, otherwise: T): T {
  try {
    return ask()
  } catch (e) {
    if (!told.has(what)) console.error(what, e)
    told.add(what)
    return otherwise
  }
}
