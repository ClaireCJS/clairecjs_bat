#include <assert.h>
#include <stdio.h>

#include "swarm_election.h"

static void exchange(swarm_election_t *screens, size_t count, int64_t time_ms)
{
    for (size_t receiver = 0; receiver < count; ++receiver) {
        for (size_t sender = 0; sender < count; ++sender) {
            if (receiver == sender) continue;
            assert(swarm_election_observe(&screens[receiver], screens[sender].self_id,
                                          screens[sender].touch_sequence, time_ms));
        }
    }
}

static void expect_leader(swarm_election_t *screens, size_t count, uint64_t leader, int64_t time_ms)
{
    for (size_t i = 0; i < count; ++i) {
        assert(swarm_election_leader(&screens[i], time_ms, 3000) == leader);
    }
}

int main(void)
{
    swarm_election_t screens[5];
    for (size_t i = 0; i < 5; ++i) swarm_election_init(&screens[i], i + 1);
    exchange(screens, 5, 0);
    expect_leader(screens, 5, 5, 0);

    swarm_election_touch(&screens[0]);
    exchange(screens, 5, 100);
    expect_leader(screens, 5, 1, 100);
    swarm_election_touch(&screens[4]);
    exchange(screens, 5, 200);
    expect_leader(screens, 5, 5, 200);
    assert(!swarm_election_observe(&screens[0], 5, 0, 250));
    expect_leader(screens, 5, 5, 250);

    exchange(screens, 4, 3300);
    expect_leader(screens, 4, 1, 3300);
    swarm_election_touch(&screens[2]);
    exchange(screens, 5, 3400);
    expect_leader(screens, 5, 3, 3400);
    puts("Five-screen election, touch handoff, stale announcements and failover passed.");
}
