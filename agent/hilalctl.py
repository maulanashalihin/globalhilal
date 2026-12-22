#!/usr/bin/env python3
"""hilalctl — validated DB writer for the GlobalHilal hilal-monitoring agent.

Mirrors the trends `newsctl` pattern: the headless agent may only call this
script (plus read-only sqlite), and every write is validated here, never by
prompt instructions alone.

Commands:
  hilalctl status            JSON snapshot: open month, pending month,
                             observation evenings, existing pending data,
                             pending witness reports, monitoring window.
  hilalctl seed <<EOF ...EOF JSON on stdin: create/promote/append the
                             pending month, close its predecessor, insert
                             sightings + references in one transaction.
  hilalctl update <<EOF ...EOF JSON on stdin: field-level content edits
                             (notes, verified flips, late Arabic fills,
                             summary refresh) on rows of the month being
                             monitored only. Start dates/deletions excluded.

Rules enforced (from prompts/update-hilal.txt + canPublish in hijri.ts):
  - Chain: new start = prev start + 29 (seen on day-29 evening) or +30
    (seen day-30 evening, or istikmal). Predecessor end/length are closed
    in the same transaction. Never forecast: no start beyond those deltas.
  - Evidence: a seen-path month needs >=1 verified `seen` sighting on the
    matching observation evening. An istikmal month (delta 30, no seen)
    needs status=confirmed and >=1 verified `not_seen` sighting — the
    1448-04/1448-06 legacy precedent (admin UI's seen-only rule does not
    apply to direct validated writes).
  - References: >=2, all https://, >=1 official/org; `confirmed` needs
    >=1 official (the decision announcement itself).
  - An already-published month's start date is immutable here; later runs
    may only append evidence or upgrade provisional -> confirmed. Start
    corrections stay with the human admin console.
  - A timestamped backup is taken before any write (last 10 kept).

DB path: $GH_DB (default /opt/globalhilal/data/app.sqlite).
Backups: $GH_BACKUP_DIR (default /opt/globalhilal-agent/backups).
GH_FAKE_NOW (ISO local datetime) overrides the clock, for tests only.
"""
import json
import os
import sqlite3
import sys
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

DB_PATH = os.environ.get("GH_DB", "/opt/globalhilal/data/app.sqlite")
BACKUP_DIR = os.environ.get("GH_BACKUP_DIR", "/opt/globalhilal-agent/backups")
WIB = ZoneInfo("Asia/Jakarta")

MONTH_NAMES_EN = [
    "Muharram", "Safar", "Rabi' al-Awwal", "Rabi' al-Akhir",
    "Jumada al-Ula", "Jumada al-Akhirah", "Rajab", "Sha'ban",
    "Ramadan", "Shawwal", "Dhu al-Qa'dah", "Dhu al-Hijjah",
]
MONTH_NAMES_AR = [
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر",
    "جمادى الأولى", "جمادى الآخرة", "رجب", "شعبان",
    "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
]


def now_wib() -> datetime:
    fake = os.environ.get("GH_FAKE_NOW")
    if fake:
        return datetime.fromisoformat(fake).replace(tzinfo=WIB)
    return datetime.now(WIB)


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_date(s: str) -> date:
    return date.fromisoformat(s)


def next_month(year: int, month: int) -> tuple[int, int]:
    return (year + 1, 1) if month == 12 else (year, month + 1)


def month_key(year: int, month: int) -> str:
    return f"{year}-{month:02d}"


def connect(readonly: bool = False) -> sqlite3.Connection:
    if readonly:
        con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    else:
        con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    return con


def table_exists(con: sqlite3.Connection, name: str) -> bool:
    return con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone() is not None


def open_month(con: sqlite3.Connection) -> sqlite3.Row | None:
    """The single open month (end_gregorian NULL) with the latest start."""
    return con.execute(
        "SELECT * FROM hijri_months WHERE end_gregorian IS NULL "
        "AND status != 'draft' ORDER BY start_gregorian DESC, id DESC LIMIT 1"
    ).fetchone()


def month_by_key(con: sqlite3.Connection, key: str) -> sqlite3.Row | None:
    return con.execute(
        "SELECT * FROM hijri_months WHERE month_key = ?", (key,)
    ).fetchone()


def sightings_of(con: sqlite3.Connection, month_id: int) -> list[dict]:
    rows = con.execute(
        "SELECT id, country, city, lat, lon, sighted_on, result, method, "
        "witness_org, verified, note_en FROM sighting_reports "
        "WHERE month_id = ? ORDER BY id", (month_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def references_of(con: sqlite3.Connection, month_id: int) -> list[dict]:
    rows = con.execute(
        "SELECT id, title_en, publisher, url, published_at, kind "
        "FROM month_references WHERE month_id = ? ORDER BY id", (month_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def pending_for(open_row: sqlite3.Row) -> dict:
    y, m = next_month(open_row["hijri_year"], open_row["hijri_month"])
    start = parse_date(open_row["start_gregorian"])
    return {
        "monthKey": month_key(y, m),
        "hijriYear": y,
        "hijriMonth": m,
        "nameEn": MONTH_NAMES_EN[m - 1],
        "nameAr": MONTH_NAMES_AR[m - 1],
        "observationDay29": (start + timedelta(days=28)).isoformat(),
        "observationDay30": (start + timedelta(days=29)).isoformat(),
    }


def window_state(open_row: sqlite3.Row, pending_existing: sqlite3.Row | None,
                 nw: datetime) -> dict:
    """Monitoring window, WIB: day-29 evening 16:00 -> next morning 13:00,
    and again day-30 evening 16:00 -> next morning 13:00 (worldwide reports
    keep arriving after Indonesian sunset; "sampai besoknya")."""
    start = parse_date(open_row["start_gregorian"])

    def at(d: date, hh: int) -> datetime:
        return datetime.combine(d, time(hh, 0), tzinfo=WIB)

    d29, d30, d31 = (start + timedelta(days=n) for n in (28, 29, 30))
    in_w1 = at(d29, 16) <= nw < at(d30, 13)
    in_w2 = at(d30, 16) <= nw < at(d31, 13)
    if pending_existing is not None and pending_existing["status"] == "confirmed":
        return {"open": False, "reason": "pending month already confirmed"}
    if in_w1 or in_w2:
        return {"open": True, "reason": "observation window (WIB)"}
    return {"open": False, "reason": "outside observation evenings"}


def cmd_status() -> int:
    nw = now_wib()
    today_wib = nw.date()
    con = connect(readonly=True)
    try:
        open_row = open_month(con)
        if open_row is None:
            print(json.dumps({
                "nowWib": nw.isoformat(), "nowUtc": now_utc_iso(),
                "latestOpenMonth": None, "pending": None,
                "pendingExisting": None, "witnessPending": [],
                "window": {"open": False, "reason": "no open month in DB"},
            }, ensure_ascii=False))
            return 0

        start = parse_date(open_row["start_gregorian"])
        pending = pending_for(open_row)
        # An already-seeded pending month IS the open month from the next
        # run on; detect it so status points at the real target.
        existing = month_by_key(con, pending["monthKey"])
        if existing is None:
            # Maybe opening month itself is provisional and its successor
            # is what `pending` says — that stays correct: rounds during
            # the window top up/apppend to `existing` when present.
            pass

        witness: list[dict] = []
        if table_exists(con, "witness_reports"):
            wrows = con.execute(
                "SELECT id, country, city, sighted_on, result, method, "
                "reporter_name FROM witness_reports "
                "WHERE month_key = ? AND status = 'pending' ORDER BY id",
                (pending["monthKey"],),
            ).fetchall()
            witness = [dict(r) for r in wrows]

        result = {
            "nowWib": nw.isoformat(),
            "nowUtc": now_utc_iso(),
            "latestOpenMonth": {
                "monthKey": open_row["month_key"],
                "nameEn": open_row["month_name_en"],
                "startGregorian": open_row["start_gregorian"],
                "status": open_row["status"],
                "dayNumberWib": (today_wib - start).days + 1,
            },
            "pending": pending,
            "pendingExisting": None if existing is None else {
                "monthKey": existing["month_key"],
                "status": existing["status"],
                "startGregorian": existing["start_gregorian"],
                "sightings": sightings_of(con, existing["id"]),
                "references": references_of(con, existing["id"]),
            },
            "witnessPending": witness,
            "window": window_state(open_row, existing, nw),
        }
        print(json.dumps(result, ensure_ascii=False))
        return 0
    finally:
        con.close()


class Reject(Exception):
    pass


def req_str(obj: dict, field: str) -> str:
    v = obj.get(field)
    if not isinstance(v, str) or not v.strip():
        raise Reject(f"missing or empty field: {field}")
    return v.strip()


def opt_str(obj: dict, field: str) -> str | None:
    v = obj.get(field)
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    return v if isinstance(v, str) else str(v)


def validate_sighting(s: dict, idx: int) -> dict:
    if not isinstance(s, dict):
        raise Reject(f"sightings[{idx}] must be an object")
    out = {
        "country": req_str(s, "country"),
        "city": opt_str(s, "city"),
        "lat": s.get("lat"),
        "lon": s.get("lon"),
        "sightedOn": req_str(s, "sightedOn"),
        "result": req_str(s, "result"),
        "method": opt_str(s, "method") or "unknown",
        "witnessOrg": opt_str(s, "witnessOrg"),
        "verified": 1 if s.get("verified") in (True, 1, "1") else 0,
        "noteEn": req_str(s, "noteEn"),
        "noteAr": opt_str(s, "noteAr"),
    }
    try:
        parse_date(out["sightedOn"])
    except ValueError:
        raise Reject(f"sightings[{idx}].sightedOn must be YYYY-MM-DD")
    if out["result"] not in ("seen", "not_seen", "cloudy"):
        raise Reject(f"sightings[{idx}].result must be seen|not_seen|cloudy")
    if out["method"] not in ("naked_eye", "telescope", "both", "unknown"):
        raise Reject(f"sightings[{idx}].method invalid")
    for k in ("lat", "lon"):
        if out[k] is not None and not isinstance(out[k], (int, float)):
            raise Reject(f"sightings[{idx}].{k} must be a number")
    return out


def validate_reference(r: dict, idx: int) -> dict:
    if not isinstance(r, dict):
        raise Reject(f"references[{idx}] must be an object")
    out = {
        "titleEn": req_str(r, "titleEn"),
        "titleAr": opt_str(r, "titleAr"),
        "publisher": req_str(r, "publisher"),
        "url": req_str(r, "url"),
        "publishedAt": opt_str(r, "publishedAt"),
        "quoteEn": req_str(r, "quoteEn"),
        "quoteAr": opt_str(r, "quoteAr"),
        "kind": opt_str(r, "kind") or "news",
    }
    if len(out["titleEn"]) < 4:
        raise Reject(f"references[{idx}].titleEn too short")
    if not out["url"].startswith("https://"):
        raise Reject(f"references[{idx}].url must be https://")
    if out["kind"] not in ("official", "news", "org", "other"):
        raise Reject(f"references[{idx}].kind invalid")
    if out["publishedAt"]:
        try:
            parse_date(out["publishedAt"])
        except ValueError:
            raise Reject(f"references[{idx}].publishedAt must be YYYY-MM-DD")
    return out


def take_backup(con: sqlite3.Connection) -> str:
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = os.path.join(BACKUP_DIR, f"app-{stamp}.sqlite")
    bcon = sqlite3.connect(dest)
    try:
        con.backup(bcon)
    finally:
        bcon.close()
    try:
        files = sorted(
            (os.path.join(BACKUP_DIR, f) for f in os.listdir(BACKUP_DIR)
             if f.startswith("app-") and f.endswith(".sqlite")),
            key=os.path.getmtime,
        )
        for old in files[:-10]:
            os.remove(old)
    except OSError:
        pass
    return dest


def insert_sighting(con: sqlite3.Connection, month_id: int, s: dict,
                    ar_fallback: list[str]) -> bool:
    """Insert unless an identical testimony already exists. Returns True if added."""
    dup = con.execute(
        "SELECT 1 FROM sighting_reports WHERE month_id = ? AND country = ? "
        "AND IFNULL(city,'') = IFNULL(?, '') AND sighted_on = ? AND result = ? "
        "AND IFNULL(witness_org,'') = IFNULL(?, '')",
        (month_id, s["country"], s["city"], s["sightedOn"], s["result"],
         s["witnessOrg"]),
    ).fetchone()
    if dup:
        return False
    note_ar = s["noteAr"]
    if note_ar is None:
        note_ar = s["noteEn"]
        ar_fallback.append(f"sighting:{s['witnessOrg'] or s['country']}")
    con.execute(
        "INSERT INTO sighting_reports (month_id, country, city, lat, lon, "
        "sighted_on, result, method, witness_org, verified, note_en, note_ar) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (month_id, s["country"], s["city"], s["lat"], s["lon"],
         s["sightedOn"], s["result"], s["method"], s["witnessOrg"],
         s["verified"], s["noteEn"], note_ar),
    )
    return True


def insert_reference(con: sqlite3.Connection, month_id: int, r: dict,
                     ar_fallback: list[str]) -> bool:
    dup = con.execute(
        "SELECT 1 FROM month_references WHERE month_id = ? AND url = ?",
        (month_id, r["url"]),
    ).fetchone()
    if dup:
        return False
    title_ar = r["titleAr"]
    if title_ar is None:
        title_ar = r["titleEn"]
        ar_fallback.append(f"reference-title:{r['url']}")
    quote_ar = r["quoteAr"]
    if quote_ar is None:
        quote_ar = r["quoteEn"]
        ar_fallback.append(f"reference-quote:{r['url']}")
    con.execute(
        "INSERT INTO month_references (month_id, title_en, title_ar, publisher, "
        "url, published_at, quote_en, quote_ar, kind) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (month_id, r["titleEn"], title_ar, r["publisher"], r["url"],
         r["publishedAt"], r["quoteEn"], quote_ar, r["kind"]),
    )
    return True


def cmd_seed() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError) as e:
        print(json.dumps({"error": f"invalid JSON on stdin: {e}"}))
        return 1
    try:
        return seed(payload)
    except Reject as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1


def seed(p: dict) -> int:
    if not isinstance(p, dict):
        raise Reject("payload must be a JSON object")
    key = req_str(p, "monthKey")
    start_s = req_str(p, "startGregorian")
    status = req_str(p, "status")
    summary_en = req_str(p, "decisionSummaryEn")
    summary_ar = opt_str(p, "decisionSummaryAr")
    if status not in ("provisional", "confirmed"):
        raise Reject("status must be provisional or confirmed")
    try:
        start = parse_date(start_s)
    except ValueError:
        raise Reject("startGregorian must be YYYY-MM-DD")

    raw_sightings = p.get("sightings")
    raw_refs = p.get("references")
    if not isinstance(raw_sightings, list) or not raw_sightings:
        raise Reject("sightings must be a non-empty array")
    if not isinstance(raw_refs, list) or len(raw_refs) < 2:
        raise Reject("references must contain at least 2 items")
    sightings = [validate_sighting(s, i) for i, s in enumerate(raw_sightings)]
    refs = [validate_reference(r, i) for i, r in enumerate(raw_refs)]

    kinds = [r["kind"] for r in refs]
    if not any(k in ("official", "org") for k in kinds):
        raise Reject("at least one reference must be kind official/org")
    if status == "confirmed" and "official" not in kinds:
        raise Reject("confirmed requires an official decision reference")

    con = connect()
    ar_fallback: list[str] = []
    try:
        # Backup BEFORE the first write (clean copy of last committed
        # state). Taken even if validation below later rejects — harmless,
        # pruned to the last 10, at most one per hourly agent run.
        backup = take_backup(con)
        existing = month_by_key(con, key)
        mode: str
        month_id: int
        prev_closed: dict | None = None

        if existing is not None and existing["status"] != "draft":
            # Append/upgrade path: start date immutable, predecessor was
            # already closed when this month was created.
            if existing["start_gregorian"] != start_s:
                raise Reject(
                    f"{key} already published starting {existing['start_gregorian']}; "
                    "refusing different start (human admin correction required)")
            if existing["status"] == "confirmed" and status != "confirmed":
                raise Reject(f"{key} already confirmed; refusing downgrade")
            mode = "appended"
            month_id = existing["id"]
        else:
            open_row = open_month(con)
            if open_row is None:
                raise Reject("no open month in DB; cannot determine predecessor")
            pending = pending_for(open_row)
            if pending["monthKey"] != key:
                raise Reject(
                    f"monthKey {key} is not the pending month {pending['monthKey']}")
            prev_start = parse_date(open_row["start_gregorian"])
            delta = (start - prev_start).days
            if delta not in (29, 30):
                raise Reject(
                    f"startGregorian must be prev start +29 (seen day 29) or "
                    f"+30 (seen day 30 / istikmal); got +{delta}")

            seen_v = [s for s in sightings
                      if s["result"] == "seen" and s["verified"]]
            notseen_v = [s for s in sightings
                         if s["result"] == "not_seen" and s["verified"]]
            for s in sightings:
                so = parse_date(s["sightedOn"])
                if not (start - timedelta(days=3) <= so <= start):
                    raise Reject(
                        f"sighting sightedOn {s['sightedOn']} outside the "
                        "observation evenings for this start date")
            if delta == 29:
                eve = prev_start + timedelta(days=28)
                if not any(parse_date(s["sightedOn"]) == eve for s in seen_v):
                    raise Reject(
                        "delta-29 start requires a verified seen sighting on "
                        f"the day-29 evening ({eve.isoformat()})")
                istikmal = False
            else:
                eve30 = prev_start + timedelta(days=29)
                seen30 = any(parse_date(s["sightedOn"]) == eve30 for s in seen_v)
                istikmal = (status == "confirmed" and any(
                    parse_date(s["sightedOn"]) in
                    (prev_start + timedelta(days=28), eve30)
                    for s in notseen_v))
                if not (seen30 or istikmal):
                    raise Reject(
                        "delta-30 start requires a verified seen sighting on "
                        f"{eve30.isoformat()} (day-30 evening), or an "
                        "istikmal: status=confirmed with a verified not_seen "
                        "on day-29/day-30 evening")

            if existing is not None:  # draft promotion
                mode = "promoted"
                month_id = existing["id"]
            else:
                mode = "created"
                month_id = con.execute(
                    "INSERT INTO hijri_months (month_key, hijri_year, hijri_month,"
                    " month_name_en, month_name_ar, start_gregorian, end_gregorian,"
                    " length_days, status, decision_summary_en, decision_summary_ar,"
                    " created_by, published_at) VALUES (?, ?, ?, ?, ?, ?, NULL,"
                    " NULL, ?, ?, ?, NULL, ?) RETURNING id",
                    (key, pending["hijriYear"], pending["hijriMonth"],
                     pending["nameEn"], pending["nameAr"], start_s, status,
                     summary_en, summary_ar or summary_en, now_utc_iso()),
                ).fetchone()[0]

            # Close predecessor in the same transaction (chain rule).
            end = start - timedelta(days=1)
            con.execute(
                "UPDATE hijri_months SET end_gregorian = ?, length_days = ?, "
                "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
                (end.isoformat(), delta, open_row["id"]),
            )
            prev_closed = {
                "monthKey": open_row["month_key"],
                "endGregorian": end.isoformat(),
                "lengthDays": delta,
            }
            if mode == "promoted":
                con.execute(
                    "UPDATE hijri_months SET start_gregorian = ?, status = ?, "
                    "decision_summary_en = ?, decision_summary_ar = ?, "
                    "published_at = COALESCE(published_at, ?), "
                    "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
                    (start_s, status, summary_en, summary_ar or summary_en,
                     now_utc_iso(), month_id),
                )

        if mode == "appended":
            # Status upgrade + summary refresh allowed; start untouched.
            new_summary_ar = summary_ar or summary_en
            con.execute(
                "UPDATE hijri_months SET status = ?, decision_summary_en = ?, "
                "decision_summary_ar = ?, "
                "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
                (status, summary_en, new_summary_ar, month_id),
            )

        added_s = sum(1 for s in sightings
                      if insert_sighting(con, month_id, s, ar_fallback))
        added_r = sum(1 for r in refs
                      if insert_reference(con, month_id, r, ar_fallback))
        con.commit()
        print(json.dumps({
            "ok": True, "mode": mode, "monthKey": key,
            "startGregorian": start_s, "status": status,
            "addedSightings": added_s, "addedReferences": added_r,
            "prevClosed": prev_closed, "backup": backup,
            "arFallback": ar_fallback,
        }, ensure_ascii=False))
        return 0
    except Reject:
        con.rollback()
        raise
    except sqlite3.Error as e:
        con.rollback()
        raise Reject(f"database error: {e}")
    finally:
        con.close()


def _upd_str(obj: dict, field: str, *, allow_empty: bool = False) -> str | None:
    if field not in obj:
        return None
    v = obj[field]
    if v is None:
        return None
    if not isinstance(v, str) or (not allow_empty and not v.strip()):
        raise Reject(f"field {field} must be a non-empty string")
    return v.strip()


def cmd_update() -> int:
    """Content corrections for the month being monitored (later developments).

    JSON on stdin: {monthKey, decisionSummaryEn?, decisionSummaryAr?,
    sightings:[{id, country?, city?, lat?, lon?, sightedOn?, result?, method?,
    witnessOrg?, verified?, noteEn?, noteAr?}],
    references:[{id, titleEn?, titleAr?, publisher?, url?, publishedAt?,
    quoteEn?, quoteAr?, kind?}]}.
    Only provided fields change; only rows of the monitoring-target month
    (the pending month, or the open month once seeded) may be touched.
    Start date and deletions stay human-admin territory.
    """
    try:
        p = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError) as e:
        print(json.dumps({"error": f"invalid JSON on stdin: {e}"}))
        return 1
    try:
        if not isinstance(p, dict):
            raise Reject("payload must be a JSON object")
        key = req_str(p, "monthKey")
        sum_en = _upd_str(p, "decisionSummaryEn")
        sum_ar = _upd_str(p, "decisionSummaryAr")
        in_sightings = p.get("sightings") or []
        in_refs = p.get("references") or []
        if not isinstance(in_sightings, list) or not isinstance(in_refs, list):
            raise Reject("sightings/references must be arrays")
        if sum_en is None and sum_ar is None and not in_sightings and not in_refs:
            raise Reject("nothing to update: provide at least one field")

        sighting_updates: list[tuple[int, dict]] = []
        for i, s in enumerate(in_sightings):
            if not isinstance(s, dict) or not isinstance(s.get("id"), int):
                raise Reject(f"sightings[{i}] needs an integer id")
            fields: dict = {}
            for f, col in (("country", "country"), ("result", "result"),
                           ("method", "method"), ("noteEn", "note_en")):
                v = _upd_str(s, f)
                if v is not None:
                    fields[col] = v
            for f, col in (("city", "city"), ("witnessOrg", "witness_org"),
                           ("noteAr", "note_ar")):
                if f in s:
                    fields[col] = _upd_str(s, f, allow_empty=True)
            if "sightedOn" in s:
                v = _upd_str(s, "sightedOn")
                try:
                    parse_date(v or "")
                except ValueError:
                    raise Reject(f"sightings[{i}].sightedOn must be YYYY-MM-DD")
                fields["sighted_on"] = v
            if "result" in fields and fields["result"] not in ("seen", "not_seen", "cloudy"):
                raise Reject(f"sightings[{i}].result invalid")
            if "method" in fields and fields["method"] not in ("naked_eye", "telescope", "both", "unknown"):
                raise Reject(f"sightings[{i}].method invalid")
            for f in ("lat", "lon"):
                if f in s and s[f] is not None and not isinstance(s[f], (int, float)):
                    raise Reject(f"sightings[{i}].{f} must be a number or null")
                if f in s:
                    fields[f] = s[f]
            if "verified" in s:
                fields["verified"] = 1 if s["verified"] in (True, 1, "1") else 0
            if not fields:
                raise Reject(f"sightings[{i}] has no updatable fields")
            sighting_updates.append((s["id"], fields))

        ref_updates: list[tuple[int, dict]] = []
        for i, r in enumerate(in_refs):
            if not isinstance(r, dict) or not isinstance(r.get("id"), int):
                raise Reject(f"references[{i}] needs an integer id")
            fields = {}
            for f, col in (("titleEn", "title_en"), ("publisher", "publisher"),
                           ("url", "url"), ("quoteEn", "quote_en"), ("kind", "kind")):
                v = _upd_str(r, f)
                if v is not None:
                    fields[col] = v
            for f, col in (("titleAr", "title_ar"), ("quoteAr", "quote_ar")):
                if f in r:
                    fields[col] = _upd_str(r, f, allow_empty=True)
            if "publishedAt" in r:
                v = _upd_str(r, "publishedAt", allow_empty=True)
                if v:
                    try:
                        parse_date(v)
                    except ValueError:
                        raise Reject(f"references[{i}].publishedAt must be YYYY-MM-DD")
                fields["published_at"] = v or None
            if "url" in fields and not fields["url"].startswith("https://"):
                raise Reject(f"references[{i}].url must be https://")
            if "kind" in fields and fields["kind"] not in ("official", "news", "org", "other"):
                raise Reject(f"references[{i}].kind invalid")
            if not fields:
                raise Reject(f"references[{i}] has no updatable fields")
            ref_updates.append((r["id"], fields))

        con = connect()
        try:
            backup = take_backup(con)
            month = month_by_key(con, key)
            if month is None:
                raise Reject(f"month {key} not found")
            open_row = open_month(con)
            target_keys = set()
            if open_row is not None:
                target_keys.add(open_row["month_key"])
                target_keys.add(pending_for(open_row)["monthKey"])
            if key not in target_keys:
                raise Reject(
                    f"{key} is not the monitoring target "
                    f"({', '.join(sorted(target_keys)) or 'none'}); archive edits "
                    "stay with the human admin")
            if sum_en is not None or sum_ar is not None:
                con.execute(
                    "UPDATE hijri_months SET "
                    "decision_summary_en = COALESCE(?, decision_summary_en), "
                    "decision_summary_ar = COALESCE(?, decision_summary_ar), "
                    "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id = ?",
                    (sum_en, sum_ar, month["id"]),
                )
            changed_s: list[int] = []
            for sid, fields in sighting_updates:
                owner = con.execute(
                    "SELECT month_id FROM sighting_reports WHERE id = ?", (sid,)
                ).fetchone()
                if owner is None or owner["month_id"] != month["id"]:
                    raise Reject(f"sighting {sid} does not belong to {key}")
                sets = ", ".join(f"{c} = ?" for c in fields)
                con.execute(
                    f"UPDATE sighting_reports SET {sets} WHERE id = ?",
                    (*fields.values(), sid),
                )
                changed_s.append(sid)
            changed_r: list[int] = []
            for rid, fields in ref_updates:
                owner = con.execute(
                    "SELECT month_id FROM month_references WHERE id = ?", (rid,)
                ).fetchone()
                if owner is None or owner["month_id"] != month["id"]:
                    raise Reject(f"reference {rid} does not belong to {key}")
                sets = ", ".join(f"{c} = ?" for c in fields)
                con.execute(
                    f"UPDATE month_references SET {sets} WHERE id = ?",
                    (*fields.values(), rid),
                )
                changed_r.append(rid)
            con.commit()
            print(json.dumps({
                "ok": True, "monthKey": key, "backup": backup,
                "summaryUpdated": sum_en is not None or sum_ar is not None,
                "updatedSightings": changed_s, "updatedReferences": changed_r,
            }, ensure_ascii=False))
            return 0
        except Reject:
            con.rollback()
            raise
        except sqlite3.Error as e:
            con.rollback()
            raise Reject(f"database error: {e}")
        finally:
            con.close()
    except Reject as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"error": "usage: hilalctl status|seed|update"}))
        return 2
    cmd = sys.argv[1]
    if cmd == "status":
        return cmd_status()
    if cmd == "seed":
        return cmd_seed()
    if cmd == "update":
        return cmd_update()
    print(json.dumps({"error": f"unknown command: {cmd}"}))
    return 2


if __name__ == "__main__":
    sys.exit(main())
