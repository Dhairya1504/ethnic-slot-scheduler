import json
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from slot_scheduler import BookingService, SchedulerConfig, SchedulerError, SlotConflictError
from slot_scheduler.locale_in import format_date, format_inr_paise, format_time_range

config = SchedulerConfig()
service = BookingService(config)
FEE = format_inr_paise(config.fee_paise)

PAGE = r"""<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Book a Styling Consultation</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: "Segoe UI", Arial, sans-serif; background: #fbf6ee; color: #2b2b2b; }
  header { background: linear-gradient(135deg, #7a1633, #b8860b); color: #fff; padding: 28px 16px; text-align: center; }
  header h1 { margin: 0 0 6px; font-size: 28px; }
  header p { margin: 0; opacity: .92; }
  main { max-width: 780px; margin: 24px auto; padding: 0 16px; }
  .card { background: #fff; border-radius: 12px; padding: 20px; margin-bottom: 18px; box-shadow: 0 2px 10px rgba(0,0,0,.08); }
  h2 { margin: 0 0 12px; font-size: 18px; color: #7a1633; }
  .row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  input[type=text], input[type=date] { padding: 10px 12px; border: 1px solid #ccc; border-radius: 8px; font-size: 16px; }
  #dateText { width: 150px; letter-spacing: 1px; }
  button { cursor: pointer; font-size: 15px; font-family: inherit; }
  .btn { padding: 10px 16px; border: 0; border-radius: 8px; background: #7a1633; color: #fff; }
  .btn.light { background: #f1e3c6; color: #5a3b00; }
  .btn:disabled { opacity: .5; cursor: not-allowed; }
  #dayInfo { margin-top: 16px; font-size: 20px; font-weight: 700; color: #3a3a3a; }
  #count { color: #666; font-size: 14px; margin-top: 2px; }
  .notice { margin-top: 12px; padding: 12px 14px; border-radius: 8px; display: none; }
  .notice.past { background: #eceff1; color: #455a64; }
  .notice.closed, .notice.full, .notice.err { background: #fdecea; color: #a12622; }
  .notice.holiday { background: #fff4d6; color: #7a5a00; }
  .notice.open, .notice.ok { background: #e6f4ea; color: #1e6b34; }
  .slots { display: grid; grid-template-columns: repeat(auto-fill, minmax(170px, 1fr)); gap: 10px; margin-top: 14px; }
  .slot { padding: 11px 8px; border-radius: 8px; border: 1.5px solid #7a1633; background: #fff; color: #7a1633; }
  .slot.selected { background: #7a1633; color: #fff; }
  .slot.booked, .slot.passed { background: #eee; color: #999; border-color: #ddd; cursor: not-allowed; text-decoration: line-through; }
  .slot small { display: block; font-size: 11px; text-decoration: none; }
  .legend { margin-top: 10px; font-size: 13px; color: #666; }
  label { display: block; margin: 12px 0 4px; font-weight: 600; font-size: 14px; }
  .form input { width: 100%; }
  #chosen { font-weight: 600; }
  .hidden { display: none; }
</style>
</head>
<body>
<header>
  <h1>Book a Styling Consultation</h1>
  <p>Saree draping &bull; Bridal lehenga trial &bull; Fitting &nbsp;|&nbsp; Fee <b>__FEE__</b> &nbsp;|&nbsp; All times in IST</p>
</header>
<main>
  <div class="card">
    <h2>1. Type any date</h2>
    <div class="row">
      <button class="btn light" id="prevBtn" title="Previous day">&larr;</button>
      <input type="text" id="dateText" placeholder="DD/MM/YYYY" maxlength="10" inputmode="numeric">
      <button class="btn light" id="nextBtn" title="Next day">&rarr;</button>
      <input type="date" id="datePicker" title="Open calendar">
      <button class="btn" id="checkBtn">Show schedule</button>
      <button class="btn light" id="todayBtn">Today</button>
    </div>
    <div id="dayInfo"></div>
    <div id="count"></div>
    <div class="notice" id="notice"></div>
    <div class="slots" id="slots"></div>
    <div class="legend hidden" id="legend">Maroon outline = available &nbsp;|&nbsp; Grey strikethrough = booked / passed</div>
  </div>

  <div class="card hidden" id="formCard">
    <h2>2. Your details</h2>
    <div id="chosen"></div>
    <div class="form">
      <label>Your name</label>
      <input type="text" id="name" placeholder="Priya Sharma">
      <label>Mobile number</label>
      <input type="text" id="phone" placeholder="+91 98765 43210">
    </div>
    <p><button class="btn" id="bookBtn">Confirm booking</button></p>
    <div class="notice" id="bookMsg"></div>
  </div>
</main>

<script>
let selected = null;
const $ = id => document.getElementById(id);
const pad = n => String(n).padStart(2, "0");

function notice(el, text, cls) {
  el.textContent = text;
  el.className = "notice " + cls;
  el.style.display = text ? "block" : "none";
}
function parseText(t) {
  const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(t.trim());
  if (!m) return null;
  const day = +m[1], month = +m[2], year = +m[3];
  const d = new Date(year, month - 1, day);
  if (year < 1900 || d.getFullYear() !== year || d.getMonth() !== month - 1 || d.getDate() !== day) return null;
  return { day, month, year };
}
const toIso = p => p.year + "-" + pad(p.month) + "-" + pad(p.day);
const toText = d => pad(d.getDate()) + "/" + pad(d.getMonth() + 1) + "/" + d.getFullYear();

async function loadSchedule() {
  selected = null;
  $("formCard").classList.add("hidden");
  $("slots").innerHTML = "";
  $("legend").classList.add("hidden");
  $("dayInfo").textContent = "";
  $("count").textContent = "";
  notice($("notice"), "", "");

  const p = parseText($("dateText").value);
  if (!p) { notice($("notice"), "Enter a valid date as DD/MM/YYYY (for example 02/12/2026).", "err"); return; }
  $("datePicker").value = toIso(p);

  const res = await fetch("/api/schedule?date=" + toIso(p));
  const data = await res.json();
  if (!res.ok) { notice($("notice"), data.error, "err"); return; }

  $("dayInfo").textContent = data.weekday + ", " + data.date_label;
  if (data.slots.length) {
    $("legend").classList.remove("hidden");
    const free = data.slots.filter(s => s.status === "available").length;
    $("count").textContent = free + " of " + data.slots.length + " slots available";
  }
  data.slots.forEach(s => {
    const b = document.createElement("button");
    b.className = "slot " + s.status;
    b.innerHTML = s.label + (s.status === "available" ? "" : "<small>" + s.status + "</small>");
    if (s.status === "available") {
      b.onclick = () => {
        selected = s;
        document.querySelectorAll(".slot").forEach(x => x.classList.remove("selected"));
        b.classList.add("selected");
        $("chosen").textContent = "Selected: " + data.date_label + ", " + s.label + " IST";
        $("formCard").classList.remove("hidden");
        notice($("bookMsg"), "", "");
      };
    } else {
      b.disabled = true;
    }
    $("slots").appendChild(b);
  });
  if (data.message) notice($("notice"), data.message, data.code);
  else notice($("notice"), "Pick a slot below.", "open");
}

function shiftDay(offset) {
  const p = parseText($("dateText").value);
  const d = p ? new Date(p.year, p.month - 1, p.day) : new Date();
  d.setDate(d.getDate() + offset);
  $("dateText").value = toText(d);
  loadSchedule();
}

$("dateText").addEventListener("input", e => {
  const digits = e.target.value.replace(/\D/g, "").slice(0, 8);
  let out = digits.slice(0, 2);
  if (digits.length > 2) out += "/" + digits.slice(2, 4);
  if (digits.length > 4) out += "/" + digits.slice(4);
  e.target.value = out;
  if (out.length === 10) loadSchedule();
});
$("dateText").addEventListener("keydown", e => { if (e.key === "Enter") loadSchedule(); });
$("checkBtn").onclick = loadSchedule;
$("prevBtn").onclick = () => shiftDay(-1);
$("nextBtn").onclick = () => shiftDay(1);
$("todayBtn").onclick = () => { $("dateText").value = toText(new Date()); loadSchedule(); };
$("datePicker").addEventListener("change", e => {
  if (!e.target.value) return;
  const [y, m, d] = e.target.value.split("-");
  $("dateText").value = d + "/" + m + "/" + y;
  loadSchedule();
});

$("bookBtn").onclick = async () => {
  if (!selected) return;
  $("bookBtn").disabled = true;
  const res = await fetch("/api/book", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: $("name").value, phone: $("phone").value, start: selected.start })
  });
  const data = await res.json();
  $("bookBtn").disabled = false;
  const text = data.ok ? "Booked! " + data.summary : data.error;
  await loadSchedule();
  $("formCard").classList.remove("hidden");
  $("chosen").textContent = "";
  notice($("bookMsg"), text, data.ok ? "ok" : "err");
};

$("todayBtn").click();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, payload):
        self._send(status, json.dumps(payload).encode("utf-8"), "application/json; charset=utf-8")

    def log_message(self, *args):  # keep the terminal clean
        pass

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/":
            self._send(200, PAGE.replace("__FEE__", FEE).encode("utf-8"), "text/html; charset=utf-8")
        elif url.path == "/api/schedule":
            try:
                day = date.fromisoformat(parse_qs(url.query)["date"][0])
            except (KeyError, ValueError):
                return self._json(400, {"error": "Invalid date."})
            schedule = service.day_schedule(day)
            self._json(200, {
                "code": schedule.code,
                "message": schedule.message,
                "date_label": format_date(day),
                "weekday": day.strftime("%A"),
                "slots": [
                    {
                        "start": row.slot.start.isoformat(),
                        "label": format_time_range(row.slot.start, row.slot.end),
                        "status": row.status,
                    }
                    for row in schedule.slots
                ],
            })
        else:
            self._json(404, {"error": "Not found."})

    def do_POST(self):
        if self.path != "/api/book":
            return self._json(404, {"error": "Not found."})
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))
            start = datetime.fromisoformat(data["start"])
            booking = service.book(data.get("name", ""), data.get("phone", ""), start)
            self._json(200, {"ok": True, "summary": booking.summary()})
        except SlotConflictError as e:
            self._json(409, {"ok": False, "error": str(e)})
        except SchedulerError as e:
            self._json(400, {"ok": False, "error": str(e)})
        except (KeyError, ValueError, TypeError):
            self._json(400, {"ok": False, "error": "Invalid request."})


if __name__ == "__main__":
    print("Open http://localhost:8000 in your browser (press Ctrl+C to stop)")
    HTTPServer(("localhost", 8000), Handler).serve_forever()