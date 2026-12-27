#pragma once

#include <stdbool.h>
#include <stdint.h>

enum { SWARM_PEER_LIMIT = 8 };

typedef struct {
    uint64_t id;
    uint64_t touch_sequence;
    int64_t last_seen_ms;
    bool present;
} swarm_peer_t;

typedef struct {
    uint64_t self_id;
    uint64_t touch_sequence;
    swarm_peer_t peers[SWARM_PEER_LIMIT];
} swarm_election_t;

void swarm_election_init(swarm_election_t *election, uint64_t self_id);
void swarm_election_touch(swarm_election_t *election);
bool swarm_election_observe(swarm_election_t *election, uint64_t peer_id,
                            uint64_t touch_sequence, int64_t now_ms);
uint64_t swarm_election_leader(const swarm_election_t *election,
                               int64_t now_ms, int64_t lease_ms);
