#include "swarm_election.h"

#include <string.h>

void swarm_election_init(swarm_election_t *election, uint64_t self_id)
{
    memset(election, 0, sizeof(*election));
    election->self_id = self_id;
}

void swarm_election_touch(swarm_election_t *election)
{
    uint64_t highest = election->touch_sequence;
    for (unsigned i = 0; i < SWARM_PEER_LIMIT; ++i) {
        if (election->peers[i].present && election->peers[i].touch_sequence > highest) {
            highest = election->peers[i].touch_sequence;
        }
    }
    if (highest != UINT64_MAX) election->touch_sequence = highest + 1;
}

bool swarm_election_observe(swarm_election_t *election, uint64_t peer_id,
                            uint64_t touch_sequence, int64_t now_ms)
{
    if (!peer_id || peer_id == election->self_id) return false;

    swarm_peer_t *slot = NULL;
    for (unsigned i = 0; i < SWARM_PEER_LIMIT; ++i) {
        swarm_peer_t *peer = &election->peers[i];
        if (peer->present && peer->id == peer_id) {
            if (touch_sequence < peer->touch_sequence || now_ms < peer->last_seen_ms) return false;
            slot = peer;
            break;
        }
        if (!peer->present && !slot) slot = peer;
    }
    if (!slot) return false;
    slot->id = peer_id;
    slot->touch_sequence = touch_sequence;
    slot->last_seen_ms = now_ms;
    slot->present = true;
    return true;
}

uint64_t swarm_election_leader(const swarm_election_t *election,
                               int64_t now_ms, int64_t lease_ms)
{
    uint64_t leader = election->self_id;
    uint64_t highest = election->touch_sequence;
    for (unsigned i = 0; i < SWARM_PEER_LIMIT; ++i) {
        const swarm_peer_t *peer = &election->peers[i];
        if (!peer->present || now_ms < peer->last_seen_ms ||
            now_ms - peer->last_seen_ms > lease_ms) continue;
        if (peer->touch_sequence > highest ||
            (peer->touch_sequence == highest && peer->id > leader)) {
            highest = peer->touch_sequence;
            leader = peer->id;
        }
    }
    return leader;
}
