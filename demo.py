from datetime import datetime, timedelta

from slot_scheduler import BookingService, SchedulerError
from slot_scheduler.locale_in import IST, format_date, format_time_range

svc = BookingService()

# Find the next day that has available slots (skips Sundays/holidays/closed time)
day = datetime.now(IST).date()
slots = svc.available_slots(day)
while not slots:
    day += timedelta(days=1)
    slots = svc.available_slots(day)

print(f"Available slots on {format_date(day)}:")
for s in slots[:5]:
    print(" ", format_time_range(s.start, s.end), "IST")

first = slots[0].start
print(svc.book("Priya Sharma", "+91 98765 43210", first).summary())
try:
    svc.book("Rohan Mehta", "9876543210", first)
except SchedulerError as e:
    print("Rejected ->", e)