// SPDX-License-Identifier: GPL-3.0-or-later
package io.github.isaactrivi14.lucius.bench;

import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.phys.Vec3;

/** What the scripts ask the game for. */
final class Game {
    private static final int STEPS_PER_SECOND = 20;

    /** How many steps in a row there has been nothing left to load or to draw. */
    private int still;
    private int loaded = -1;

    static boolean inWorld(Minecraft client) {
        return client.level != null && client.player != null && client.getSingleplayerServer() != null;
    }

    static void command(Minecraft client, String text) {
        MinecraftServer server = client.getSingleplayerServer();
        server.execute(() -> server.getCommands().performPrefixedCommand(server.createCommandSourceStack(), text));
    }

    /** Takes the player there at once, however far it is: the server decides it. */
    static void jump(Minecraft client, Route.View view) {
        command(client, String.format(Locale.ROOT, "tp @a %.3f %.3f %.3f %.3f %.3f", view.x(), view.y(), view.z(), view.yaw(), view.pitch()));
    }

    static boolean near(Minecraft client, Route.View view) {
        LocalPlayer player = client.player;
        return player != null && player.position().distanceToSqr(new Vec3(view.x(), view.y(), view.z())) < 64 * 64;
    }

    /** Moves the player in this step; the game itself draws the way between one step and the next. */
    static void move(Minecraft client, Route.View view) {
        LocalPlayer player = client.player;
        player.setDeltaMovement(Vec3.ZERO);
        player.setPos(view.x(), view.y(), view.z());
        turn(client, view);
    }

    static void turn(Minecraft client, Route.View view) {
        client.player.setYRot(view.yaw());
        client.player.setXRot(view.pitch());
    }

    void startWaiting() {
        still = 0;
        loaded = -1;
    }

    /** Whether everything around has been there, and drawn, for these seconds. */
    boolean settled(Minecraft client, int seconds) {
        int now = client.level.getChunkSource().getLoadedChunksCount();
        boolean quiet = now == loaded && now > Route.VIEW_DISTANCE * Route.VIEW_DISTANCE && client.levelRenderer.hasRenderedAllSections();
        loaded = now;
        still = quiet ? still + 1 : 0;
        return still >= seconds * STEPS_PER_SECOND;
    }

    int loaded() {
        return loaded;
    }
}
