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

/** Unexecuted, so callers can batch it with other statements. */
export const saveSetting = (db: D1Database, key: string, value: string) =>
  db
    .prepare(
      "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
    )
    .bind(key, value);

/** Console time zone: auto uses each browser's time zone. */
export function validDisplayTimeZone(value: string): boolean {
  if (value === "auto") return true;
  if (!value || value.length > 100 || /^[./]/.test(value)) return false;
  try {
    new Intl.DateTimeFormat("en", { timeZone: value });
    return true;
  } catch {
    return false;
  }
}
