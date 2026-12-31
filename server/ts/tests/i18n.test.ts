import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { LocalSqlite } from "../sqlite.ts";
import { handleApp, type AppEnv } from "../app.ts";
import { exportBackup, stageBackup } from "../backup.ts";
import {
  LANGUAGES,
  MESSAGE_KEYS,
  browserLanguage,
  clientTranslations,
  resolveLanguage,
  translateMessage,
  translator,
} from "../i18n.ts";
import { METRICS } from "../metrics.ts";
import {
  displayTimeZone,
  saveSetting,
  serverTimeZone,
  setting,
} from "../settings.ts";
import { metricUnit, scaleBatteries, timeLabel, weightLabel } from "../ui.ts";
import { scalesWorkspace } from "../integrated_ui.ts";

test("Accept-Language picks the best supported language", () => {
  assert.equal(browserLanguage("de-DE,de;q=0.9,en;q=0.8"), "de");
  assert.equal(browserLanguage("fr-FR,fr;q=0.9,de;q=0.5,en;q=0.7"), "en");
  assert.equal(browserLanguage("en;q=0.2, DE-at"), "de");
  assert.equal(browserLanguage("de;q=0,en"), "en");
  assert.equal(browserLanguage("fr, it"), null);
  assert.equal(browserLanguage(null), null);
  assert.equal(resolveLanguage(null, "de"), "de");
  assert.equal(resolveLanguage("auto", "fr"), "en");
  assert.equal(resolveLanguage("en", "de"), "en");
  assert.equal(resolveLanguage("de", "en"), "de");
  assert.equal(resolveLanguage("xx", "de"), "de");
});

test("every catalog matches the English placeholders", () => {
  const en = translator("en");
  const placeholders = (text: string) =>
    [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort();
  for (const language of LANGUAGES) {
    const t = translator(language);
    for (const key of MESSAGE_KEYS) {
      assert.ok(t(key).trim(), `${language}:${key} is empty`);
      assert.deepEqual(
        placeholders(t(key)),
        placeholders(en(key)),
        `${language}:${key} placeholders`,
      );
    }
  }
  assert.equal(
    translator("de")("reading.position", { position: 2 }),
    "Position 2",
  );
});

test("server messages are translated when shown", () => {
  assert.equal(
    translateMessage("Reading assigned", "de"),
    "Messung zugeordnet",
  );
  assert.equal(translateMessage("Reading assigned", "en"), "Reading assigned");
  assert.equal(
    translateMessage("Invalid MAC address", "de"),
    "Ungültige MAC-Adresse",
  );
  assert.equal(translateMessage("Invalid goff", "de"), "Ungültiger Wert: goff");
  assert.equal(
    translateMessage("User Jane Doe added as stable scale ID 7", "de"),
    "Person Jane Doe mit fester Waagen-ID 7 angelegt",
  );
  for (const count of [1, 7]) {
    const english = `This scale already keeps ${count} Withings ${count === 1 ? "person" : "people"} not imported here; a scale can have at most eight users`;
    assert.match(
      translateMessage(english, "de"),
      new RegExp(`^Diese Waage behält bereits ${count} Withings-Person`),
    );
  }
  assert.equal(translateMessage("Something new", "de"), "Something new");
});

test("firmware.js strings in the catalog still exist in the script", () => {
  const script = readFileSync(
    new URL("../../static/firmware.js", import.meta.url),
    "utf8",
  );
  const english = translator("en");
  const keys = MESSAGE_KEYS.filter((key) => key.startsWith("fw."));
  assert.ok(keys.length > 100);
  for (const key of keys) {
    // Stage names arrive from the bridge, not from this script.
    if (key.startsWith("fw.stage")) continue;
    for (const part of english(key).split(/\{\w+\}/))
      if (part.trim().length > 3)
        assert.ok(script.includes(part), `firmware.js lacks "${part}"`);
  }
  assert.deepEqual(clientTranslations("en", "fw."), []);
});

test("every progress stage the bridge or page reports has a translation", () => {
  const bridge = new URL("../../../bridge/src/yow_bridge/", import.meta.url);
  const sources = readdirSync(bridge, { recursive: true })
    .filter((file) => String(file).endsWith(".py"))
    .map((file) => readFileSync(new URL(String(file), bridge), "utf8"));
  sources.push(
    readFileSync(new URL("../../static/firmware.js", import.meta.url), "utf8"),
  );
  // Stages are reported as literals: progress("…") or stage="…" / stage: "…".
  const stages = new Set(
    sources.flatMap((source) =>
      [
        ...source.matchAll(
          /\bprogress\(\s*"([^"]+)"|\bstage(?:=|: )"([^"]+)"/g,
        ),
      ].map((match) => (match[1] ?? match[2]).replaceAll("_", " ")),
    ),
  );
  assert.ok(stages.has("Firmware Ready") && stages.has("transferring"));
  const english = translator("en");
  const translated = new Set(
    MESSAGE_KEYS.filter((key) => key.startsWith("fw.stage")).map((key) =>
      english(key),
    ),
  );
  for (const stage of stages)
    assert.ok(translated.has(stage), `no fw.stage key for "${stage}"`);
  for (const stage of translated)
    assert.ok(stages.has(stage), `fw.stage key for unused "${stage}"`);
});

test("metric units follow the display language", () => {
  const unit = (key: string, language: "en" | "de") =>
    metricUnit(METRICS.find((m) => m.key === key)!, translator(language));
  assert.equal(unit("metabolic_age_years", "de"), "Jahre");
  assert.equal(unit("basal_metabolic_rate_kcal", "de"), "kcal/Tag");
  assert.equal(unit("basal_metabolic_rate_kcal", "en"), "kcal/day");
  assert.equal(unit("heart_rate_bpm", "de"), "bpm");
});

test("dates and weights follow the display language", () => {
  const row = { weight_value: 70300, weight_unit: -3 };
  assert.equal(weightLabel(row, "kg"), "70.30 kg");
  assert.equal(weightLabel(row, "kg", "de"), "70,30 kg");
  assert.equal(weightLabel(row, "lb", "de"), "155,0 lb");
  assert.equal(
    weightLabel({ weight_value: 1234567, weight_unit: -3 }, "kg"),
    "1234.57 kg",
  );
  assert.match(timeLabel(1793000000, "de"), /^\d\d\.\d\d\.2026, \d\d:\d\d$/);
  assert.equal(timeLabel(0, "de"), "Unbekannt");
  assert.equal(timeLabel(1793000000, "de", "UTC"), "26.10.2026, 07:33");
  assert.equal(
    timeLabel(1793000000, "de", "America/New_York"),
    "26.10.2026, 03:33",
  );
});

test("an empty or unusual TZ falls back to UTC", () => {
  const before = process.env.TZ;
  try {
    for (const [tz, zone] of [
      ["Europe/Berlin", "Europe/Berlin"],
      ["", "UTC"],
      ["Mars/Olympus", "UTC"],
      [":/etc/localtime", "UTC"],
    ]) {
      process.env.TZ = tz;
      assert.equal(serverTimeZone(), zone, `TZ=${tz}`);
    }
  } finally {
    if (before === undefined) delete process.env.TZ;
    else process.env.TZ = before;
  }
});

test("the display zone falls back to the server, then to the first scale", async () => {
  const directory = mkdtempSync(join(tmpdir(), "yow-zone-test-"));
  const store = new LocalSqlite(join(directory, "test.sqlite3"));
  const db = store.asD1();
  const before = process.env.TZ;
  const addScale = (id: number, zone: string | null) =>
    db
      .prepare(
        "INSERT INTO scales(id,label,model,mac,secret,time_zone) VALUES(?,'Scale','WBS04',?,'0123456789abcdef',?)",
      )
      .bind(id, `02000000000${id}`, zone)
      .run();
  try {
    process.env.TZ = "UTC";
    assert.equal(await displayTimeZone(db), "UTC");
    await addScale(1, null);
    assert.equal(await displayTimeZone(db), "UTC");
    await addScale(2, "Mars/Olympus");
    await addScale(4, "America/New_York");
    await addScale(5, "Asia/Tokyo");
    assert.equal(await displayTimeZone(db), "America/New_York");
    process.env.TZ = "Europe/Berlin";
    assert.equal(await displayTimeZone(db), "Europe/Berlin");
    process.env.TZ = "UTC";
    await saveSetting(db, "display_time_zone", "UTC").run();
    assert.equal(await displayTimeZone(db), "UTC");
    await saveSetting(db, "display_time_zone", "Mars/Olympus").run();
    assert.equal(await displayTimeZone(db), "America/New_York");
  } finally {
    if (before === undefined) delete process.env.TZ;
    else process.env.TZ = before;
    store.close();
    rmSync(directory, { recursive: true, force: true });
  }
});

test("battery texts follow the display language", () => {
  const scale = {
    id: 1,
    label: "Bathroom",
    model: "WBS04",
    mac: "0024e4000001",
    secret: "s",
    battery_level: 12,
    last_session_at: 1793000000,
    settings_ready: 1,
  };
  const pill = scaleBatteries([scale], "de");
  assert.match(pill, /12 %/);
  assert.match(pill, /Bald aufladen/);
  assert.match(pill, /title="Akkustand gemeldet am \d\d\.\d\d\.2026/);
  const card = scalesWorkspace([scale], "csrf", [], "de");
  assert.match(card, /<th>Akku<\/th><td>12 %/);
  assert.match(card, /Gemeldet am \d\d\.\d\d\.2026/);
  assert.match(
    scalesWorkspace([{ ...scale, battery_level: null }], "csrf", [], "de"),
    /<th>Akku<\/th><td>Noch nicht gemeldet<\/td>/,
  );
  assert.match(
    scaleBatteries([{ ...scale, model: "WBS06" }], "de"),
    /Batterien wechseln/,
  );
});

test("dashboard and settings follow the browser or the saved language", async () => {
  const directory = mkdtempSync(join(tmpdir(), "yow-i18n-test-"));
  const store = new LocalSqlite(join(directory, "test.sqlite3"));
  const env: AppEnv = {
    DB: store.asD1(),
    YOW_BOOTSTRAP_TOKEN: "dummy-test-bootstrap-token",
  };
  let cookie = "";
  let csrf = "";
  const request = (
    path: string,
    acceptLanguage = "",
    method = "GET",
    fields?: Record<string, string>,
  ) => {
    const headers: Record<string, string> = {};
    if (cookie) headers.Cookie = cookie;
    if (acceptLanguage) headers["Accept-Language"] = acceptLanguage;
    if (fields) headers["Content-Type"] = "application/x-www-form-urlencoded";
    return handleApp(
      new Request(`https://local.test${path}`, {
        method,
        headers,
        body: fields
          ? new URLSearchParams({ _csrf: csrf, ...fields }).toString()
          : undefined,
      }),
      env,
    );
  };
  try {
    const first = await request("/setup");
    cookie = first.headers.get("set-cookie")!.split(";")[0];
    csrf = /name="_csrf" value="([a-f0-9]+)"/.exec(await first.text())![1];
    const setup = await request("/setup", "", "POST", {
      bootstrap_token: "dummy-test-bootstrap-token",
      password: "password-123",
      confirm: "password-123",
    });
    assert.equal(setup.status, 303);
    cookie = setup.headers.get("set-cookie")!.split(";")[0];

    const english = await (await request("/")).text();
    csrf = /name="_csrf" value="([a-f0-9]+)"/.exec(english)![1];
    assert.match(english, /<html lang="en">/);
    assert.match(english, />Readings</);
    assert.match(english, /No users have been added yet\./);

    const german = await (await request("/", "de-DE,de;q=0.9")).text();
    assert.match(german, /<html lang="de">/);
    assert.match(german, /<title>Dashboard · YourOwnWeigh<\/title>/);
    assert.match(german, />Messungen</);
    assert.match(german, />Abmelden</);
    assert.match(german, /Es wurden noch keine Personen angelegt\./);

    const settings = await (await request("/admin", "de")).text();
    assert.match(settings, /<h2>Anzeige<\/h2>/);
    assert.match(
      settings,
      /<option value="auto" selected>Browser-Standard<\/option>/,
    );
    assert.match(settings, /<option value="de">Deutsch<\/option>/);

    const saved = await request("/preferences", "en", "POST", {
      weight_unit: "kg",
      language: "de",
    });
    assert.equal(saved.status, 303);
    const savedAt = new URL(
      saved.headers.get("location") ?? "",
      "https://local.test",
    );
    assert.match(
      await (await request(savedAt.pathname + savedAt.search, "en")).text(),
      /<p class="flash" role="status">Anzeigeeinstellungen gespeichert<\/p>/,
    );
    assert.match(await (await request("/", "en")).text(), /<html lang="de">/);

    const keepsLanguage = await request("/preferences", "en", "POST", {
      weight_unit: "lb",
    });
    assert.equal(keepsLanguage.status, 303);
    assert.match(await (await request("/", "en")).text(), /<html lang="de">/);

    const invalid = await request("/preferences", "en", "POST", {
      weight_unit: "kg",
      language: "fr",
    });
    assert.equal(
      new URL(
        invalid.headers.get("location") ?? "",
        "https://local.test",
      ).searchParams.get("notice"),
      "Invalid display language",
    );
    assert.match(await (await request("/", "en")).text(), /<html lang="de">/);

    // Saving the form with the zone as shown keeps it automatic.
    await request("/preferences", "en", "POST", {
      weight_unit: "kg",
      time_zone: await displayTimeZone(env.DB),
    });
    assert.equal(await setting(env.DB, "display_time_zone"), null);

    const zoneSaved = await request("/preferences", "en", "POST", {
      weight_unit: "kg",
      time_zone: "Asia/Tokyo",
    });
    assert.equal(zoneSaved.status, 303);
    const inTokyo = await (await request("/admin", "en")).text();
    assert.match(inTokyo, /data-selected-zone="Asia\/Tokyo"/);
    await request("/preferences", "en", "POST", { weight_unit: "lb" });
    assert.equal(await setting(env.DB, "display_time_zone"), "Asia/Tokyo");

    const unknownZone = await request("/preferences", "en", "POST", {
      weight_unit: "kg",
      time_zone: "Mars/Olympus",
    });
    assert.equal(
      new URL(
        unknownZone.headers.get("location") ?? "",
        "https://local.test",
      ).searchParams.get("notice"),
      "Unknown time zone",
    );
    assert.equal(await setting(env.DB, "display_time_zone"), "Asia/Tokyo");

    // Every page shows the reading in that zone, 16:33 in Tokyo.
    await env.DB.batch([
      env.DB.prepare(
        "INSERT INTO users(id,name,short_name,height_cm,age_years,sex,reference_weight_kg,created_at) VALUES(1,'Jane','JAN',170,40,1,60,1)",
      ),
      env.DB.prepare(
        "INSERT INTO scales(id,label,model,mac,secret,settings_ready,battery_level,last_session_at,firmware_version,firmware_confirmed_at,firmware_source) VALUES(1,'Bathroom','WBS06','020000000001','0123456789abcdef',1,80,1793000000,127,1793000000,'wifi')",
      ),
      env.DB.prepare(
        `INSERT INTO readings(id,scale_id,user_id,attribution,candidate_ids,attribstatus,meastime,time_quality,weight_value,weight_unit,measures_json,payload_hash,first_received_at,last_received_at) VALUES(1,1,1,'assigned','[]',0,1793000000,'trusted',70000,-3,'[]','${"a".repeat(64)}',1793000000,1793000000)`,
      ),
    ]);
    for (const [path, times] of [
      ["/", 1],
      ["/readings", 1],
      ["/users/1/readings", 1],
      ["/scales", 3],
    ] as const) {
      const shown = await (await request(path, "en")).text();
      const found = shown.match(/26\.10\.2026, \d\d:\d\d/g) ?? [];
      assert.ok(found.length >= times, `${path}: ${found.length} times`);
      assert.deepEqual([...new Set(found)], ["26.10.2026, 16:33"], path);
    }

    const backup = await exportBackup(env.DB);
    assert.equal(
      backup.sections.settings.find((r) => r.key === "display_time_zone")
        ?.value,
      "Asia/Tokyo",
    );
    const badZone = structuredClone(backup);
    badZone.sections.settings.find(
      (r) => r.key === "display_time_zone",
    )!.value = "Mars/Olympus";
    const staged = await stageBackup(env.DB, JSON.stringify(badZone), "admin");
    const rows = await env.DB.prepare(
      "SELECT * FROM backup_staging_rows",
    ).all();
    assert.ok(staged && rows.results.length);
    assert.doesNotMatch(JSON.stringify(rows.results), /display_time_zone/);
    assert.equal(
      backup.sections.settings.find((r) => r.key === "display_language")?.value,
      "de",
    );
  } finally {
    store.close();
    rmSync(directory, { recursive: true, force: true });
  }
});
