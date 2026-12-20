/*
 * Makes one Wesnoth game repeatable. Preloaded by eval_wesnoth.py for each game.
 *
 * --rng-seed only calls srand(), and the binary never calls rand(). Wesnoth seeds the faction draw,
 * traits and every attack from boost::random_device. This replaces random_device's output with a
 * stream that depends only on WESNOTH_RNG_STREAM.
 */
#include <stdint.h>
#include <stdlib.h>

static uint64_t state;
static int ready;

/* boost::random::random_device::operator()() */
unsigned int _ZN5boost6random13random_deviceclEv(void *self)
{
    (void)self;
    if (!ready) {
        const char *s = getenv("WESNOTH_RNG_STREAM");
        state = 0xcbf29ce484222325ULL; /* FNV-1a */
        for (; s && *s; s++)
            state = (state ^ (unsigned char)*s) * 0x100000001b3ULL;
        ready = 1;
    }
    /* SplitMix64 */
    state += 0x9e3779b97f4a7c15ULL;
    uint64_t z = state;
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return (unsigned int)(z ^ (z >> 31));
}
