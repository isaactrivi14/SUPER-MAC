// SPDX-License-Identifier: GPL-3.0-or-later
package io.github.isaactrivi14.lucius.bench;

/** Where the camera is at each moment, by the time that has gone by and never by the frames. */
final class Route {
    record View(double x, double y, double z, float yaw, float pitch) {
    }

    static final long SEED = 20261223L;
    static final int VIEW_DISTANCE = 12;
    static final int SIMULATION_DISTANCE = 8;
    /** The circle and what is seen from it: how far the world has to be made. */
    static final double RADIUS = 200;
    private static final double HEIGHT = 125;
    private static final float DOWN = 18;
    private static final double SPEED = 20;

    /** New land starts here, and it goes by faster than any computer makes it. */
    private static final double FAR = 20_000;
    private static final double RUSH = 40;

    private Route() {
    }

    /** Around the centre of the world that is already made. */
    static View circle(double seconds) {
        double angle = seconds * SPEED / RADIUS;
        // Facing where it goes: at zero degrees the game looks towards +z.
        return new View(RADIUS * Math.cos(angle), HEIGHT, RADIUS * Math.sin(angle), (float) Math.toDegrees(angle), DOWN);
    }

    /** Straight ahead over land that nobody has seen. */
    static View line(double seconds) {
        return new View(FAR + RUSH * seconds, HEIGHT, 0, -90, DOWN);
    }
}
