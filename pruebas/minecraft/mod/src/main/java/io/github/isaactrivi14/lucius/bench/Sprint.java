// SPDX-License-Identifier: GPL-3.0-or-later
package io.github.isaactrivi14.lucius.bench;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.server.MinecraftServer;

/**
 * The steps of the world one after the other, without waiting for the time of each one (/tick sprint).
 * They go twice. The first time finishes what was left of the flight and warms Java up; the second is
 * the one that counts, from the end of its first step to the end of its last.
 */
final class Sprint {
    private static final int ROUNDS = 2;

    private final int steps;

    /** Only the thread of the world touches these four. */
    private int round;
    private int made;
    private long first;
    private long last;

    private volatile double milliseconds;
    private volatile String trouble;

    Sprint(int steps) {
        this.steps = steps;
        ServerTickEvents.END_SERVER_TICK.register(this::stepped);
    }

    void start(MinecraftServer server) {
        server.execute(() -> begin(server));
    }

    /** What each step took, or 0 while it is not known. */
    double milliseconds() {
        if (trouble != null) {
            throw new IllegalStateException(trouble);
        }
        return milliseconds;
    }

    private void begin(MinecraftServer server) {
        round++;
        made = 0;
        server.tickRateManager().requestGameToSprint(steps);
    }

    private void stepped(MinecraftServer server) {
        if (round == 0 || round > ROUNDS) {
            return;
        }
        if (server.tickRateManager().isSprinting()) {
            last = System.nanoTime();
            if (made++ == 0) {
                first = last;
            }
            return;
        }
        BenchMod.say("carrera " + round + ": " + made + " pasos, " + (last - first) / 1_000_000 + " ms");
        if (made < steps) {
            round = ROUNDS + 1;
            trouble = "el mundo dio " + made + " pasos seguidos, y no " + steps;
        } else if (round < ROUNDS) {
            begin(server);
        } else {
            round++;
            milliseconds = (last - first) / 1e6 / (made - 1);
        }
    }
}
