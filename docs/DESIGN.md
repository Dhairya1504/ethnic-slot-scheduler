# Design Note: Appointment Slot Scheduler (D2C Ethnic Wear)

Use case: customers book styling / fitting consultations (saree draping, bridal lehenga trial).

## Data model
- **SchedulerConfig** (immutable): timezone (default Asia/Kolkata), weekly working hours
  (weekday -> open/close), slot length, buffer, holiday calendar, min lead time, fee in paise.
- **IndianHolidays**: calendar object; fixed national holidays work for any year, Diwali is a
  lookup table (2025-2030). Supports `day in holidays` and `holidays[day]`.
- **Slot**: timezone-aware (start, end). Generated on demand, never stored.
- **DaySchedule**: for one date -> code (open/full/past/holiday/closed), message, and slots
  each marked available / booked / passed.
- **Booking**: id, customer name, phone, start, end, fee_paise. In memory
  (replaceable by a DB behind the same service API).
- Money is stored as **integer paise** (no float rounding errors).

## Key algorithms
1. **Slot generation**: for a local date, return [] if holiday or closed weekday. Otherwise start at
   opening time and step by (slot + buffer) while start + slot <= closing time.
2. **Conflict detection**: each booking occupies the half-open window [start, end + buffer).
   Two bookings conflict iff their windows overlap:
   `a.start < b.end + buffer and b.start < a.end + buffer`.
   Back-to-back bookings exactly at the buffer boundary are allowed.
3. **Day schedule**: generate the grid, then mark each slot passed (before now + lead time),
   booked (conflicts with a booking) or available. Works for any date, past or future.
4. **Booking flow**: validate input -> past/lead time -> holiday -> closed day -> on slot grid ->
   no conflict. Conflict check and insert happen under a lock, so two concurrent
   requests cannot both succeed.

## Timezone handling
- Inputs must be timezone-aware (naive datetimes are rejected). Everything is converted to IST
  to decide "which day" and "which working hours".
  Example: 01/12/2026 20:00 UTC = 02/12/2026 01:30 IST, so it is checked against 02/12 hours.
- Display always uses DD/MM/YYYY, 12-hour time and "IST".

## Edge cases covered
Exact double booking | partial overlap / containment | buffer boundary | slot ending exactly at
closing | slot overrunning closing | holiday (any year) | closed weekday | past date | lead-time
violation | naive datetime | UTC input crossing midnight | off-grid start | cancel then rebook |
cancel unknown id | invalid phone / blank name | fully booked day | concurrent booking.

## India locale
Rupee with lakh/crore grouping (₹1,23,45,678.90), compact form (₹2.50 L, ₹1.50 Cr),
DD/MM/YYYY dates, IST times, Indian mobile number validation.