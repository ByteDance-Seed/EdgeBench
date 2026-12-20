/* NetHack's moon phase, Friday the 13th and night checks read the C library's time().
   The judge preloads this into each game, so those checks see one fixed moment.
   2026-11-03 12:00:00 UTC: not new or full moon, not Friday the 13th, not night.
   This applies to the whole game process, so Python's time.ctime(), time.localtime() and time.gmtime()
   with no argument freeze too; time.time(), time.monotonic() and datetime.now() still advance. */
#include <time.h>

time_t time(time_t *out) {
    time_t now = 1793707200;
    if (out) *out = now;
    return now;
}
