/** Key/value rows of the settings table. */
export async function setting(
  db: D1Database,
  key: string,
): Promise<string | null> {
  const row = await db
    .prepare("SELECT value FROM settings WHERE key=?")
    .bind(key)
    .first<{ value: string }>();
  return row?.value ?? null;
}

/** Whether the runtime knows this IANA time zone. */
export function isTimeZone(value: unknown): value is string {
  if (typeof value !== "string") return false;
  try {
    new Intl.DateTimeFormat("en", { timeZone: value });
    return true;
  } catch {
    return false;
  }
}

/** `TZ`, or UTC on Cloudflare.
 * An empty or unusual `TZ` resolves to a name `Intl` itself rejects. */
export function serverTimeZone(): string {
  const zone = new Intl.DateTimeFormat().resolvedOptions().timeZone;
  return isTimeZone(zone) ? zone : "UTC";
}

/** The zone the web app shows times in. Until one is saved, a server on UTC
 * (Cloudflare, Docker without `TZ`) uses the zone of its first scale. */
export async function displayTimeZone(db: D1Database): Promise<string> {
  const saved = await setting(db, "display_time_zone");
  if (isTimeZone(saved)) return saved;
  const server = serverTimeZone();
  if (server !== "UTC") return server;
  const scales = await db
    .prepare("SELECT time_zone FROM scales ORDER BY id")
    .all<{ time_zone: string | null }>();
  return scales.results.map((s) => s.time_zone).find(isTimeZone) ?? server;
}

/** Unexecuted, so callers can batch it with other statements. */
export const saveSetting = (db: D1Database, key: string, value: string) =>
  db
    .prepare(
      "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
    )
    .bind(key, value);
