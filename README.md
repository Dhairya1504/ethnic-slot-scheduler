# Ethnic-Wear Appointment Slot Scheduler

Slot booking service for a D2C ethnic-wear brand (styling / fitting consultations).
Generates availability from working hours, holidays and buffers, and rejects double bookings.
India-locale aware: ₹ with lakh/crore grouping, IST, DD/MM/YYYY.

![Test report](docs/test-report.png)

## Features
- Slot generation with timezone handling (IST default, any input timezone accepted)
- Works for **any date**: day schedule shows available / booked / passed slots, or the reason
  the day has none (holiday, Sunday, past date, fully booked)
- Buffer-aware, thread-safe conflict detection with customer-friendly error messages
- Holidays for any year (fixed national holidays) plus Diwali 2025-2030
- Money stored as integer paise; formatting like ₹1,23,45,678.90 / ₹2.50 L / ₹1.50 Cr
- Optional browser demo (standard library only)

## Setup
```bash
git clone https://github.com/<your-username>/ethnic-slot-scheduler.git
cd ethnic-slot-scheduler
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run
```bash
pytest -v             # run all tests
python demo.py        # terminal demo: booking + rejected double booking
python web_app.py     # browser demo at http://localhost:8000
```

## Usage
```python
from datetime import date
from slot_scheduler import BookingService

svc = BookingService()
schedule = svc.day_schedule(date(2026, 12, 2))
print(schedule.code, [s.status for s in schedule.slots][:3])
```

## Design
See [docs/DESIGN.md](docs/DESIGN.md) for the data model, algorithms and edge cases.

## Configuration
Edit `SchedulerConfig`: working hours, slot_minutes, buffer_minutes, holidays, min_lead_minutes, fee_paise.

## Limitations / next steps
In-memory storage (swap for PostgreSQL with an exclusion constraint), lunch breaks, multiple
stylists. Diwali dates are listed for 2025-2030 only; verify against an official calendar.