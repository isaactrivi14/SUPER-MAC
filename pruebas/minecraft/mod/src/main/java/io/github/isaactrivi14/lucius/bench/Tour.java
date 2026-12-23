// SPDX-License-Identifier: GPL-3.0-or-later
package io.github.isaactrivi14.lucius.bench;

import com.mojang.blaze3d.platform.Window;
import com.mojang.blaze3d.systems.RenderSystem;
import java.io.BufferedOutputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Properties;
import java.util.concurrent.atomic.AtomicInteger;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerChunkEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.server.ServerTickRateManager;

/** The measures: a flight over the world, new land, and the steps of the world as fast as they go. */
final class Tour implements BenchMod.Script {
    private enum Step {
        WORLD, READY, FLIGHT, LEAVE, LAND, RETURN, STEPS, END
    }

    private static final int MOST_FRAMES = 2_000_000;
    private static final int MOST_WAIT_S = 420;

    private final Path folder;
    private final int flightSeconds;
    private final int landSeconds;
    private final int steps;

    /** Made before the flight, so that writing down a frame asks for no memory. */
    private final long[] frames = new long[MOST_FRAMES];
    private int count;

    private final Game game = new Game();
    private final AtomicInteger generated = new AtomicInteger();
    private final List<String> results = new ArrayList<>();
    private volatile long sprintStart;
    private volatile long sprintEnd;

    private Step step = Step.WORLD;
    private long since = System.nanoTime();
    private long lastWord = since;

    Tour(Path folder, Properties settings) {
        this.folder = folder;
        flightSeconds = Integer.parseInt(settings.getProperty("vuelo_s"));
        landSeconds = Integer.parseInt(settings.getProperty("terreno_s"));
        steps = Integer.parseInt(settings.getProperty("pasos"));
        ServerChunkEvents.CHUNK_GENERATE.register((level, chunk) -> generated.incrementAndGet());
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            ServerTickRateManager rate = server.tickRateManager();
            if (sprintStart != 0 && sprintEnd == 0 && !rate.isSprinting()) {
                sprintEnd = System.nanoTime();
            }
        });
    }

    @Override
    public void tick(Minecraft client) throws IOException {
        long now = System.nanoTime();
        double seconds = (now - since) / 1e9;
        if (now - lastWord > 15_000_000_000L) {
            lastWord = now;
            BenchMod.say(String.format(Locale.ROOT, "sigue %s %.0f s", step, seconds));
        }
        switch (step) {
            case WORLD -> {
                if (Game.inWorld(client)) {
                    BenchMod.say("mundo");
                    go(Step.READY);
                }
            }
            case READY -> {
                if (waited(client, seconds)) {
                    describe(client);
                    BenchMod.say("vuelo");
                    generated.set(0);
                    count = 0;
                    go(Step.FLIGHT);
                }
            }
            case FLIGHT -> {
                if (seconds < flightSeconds) {
                    Game.move(client, Route.circle(seconds));
                } else {
                    int drawn = count;
                    go(Step.LEAVE);
                    BenchMod.say("volado");
                    write(drawn);
                    result("generados_en_vuelo", generated.get());
                    Game.jump(client, Route.line(0));
                }
            }
            case LEAVE -> {
                if (Game.near(client, Route.line(0))) {
                    BenchMod.say("terreno");
                    generated.set(0);
                    go(Step.LAND);
                }
            }
            case LAND -> {
                if (seconds < landSeconds) {
                    Game.move(client, Route.line(seconds));
                } else {
                    result("terreno_nuevo", generated.get() / seconds);
                    Game.jump(client, Route.circle(0));
                    go(Step.RETURN);
                }
            }
            case RETURN -> {
                if (Game.near(client, Route.circle(0)) && waited(client, seconds)) {
                    BenchMod.say("pasos");
                    go(Step.STEPS);
                    var server = client.getSingleplayerServer();
                    server.execute(() -> {
                        server.tickRateManager().requestGameToSprint(steps);
                        sprintStart = System.nanoTime();
                    });
                }
            }
            case STEPS -> {
                if (sprintEnd != 0) {
                    result("ms_tick", (sprintEnd - sprintStart) / 1e6 / steps);
                    Files.write(folder.resolve("resultado.txt"), results);
                    BenchMod.say("fin");
                    go(Step.END);
                    client.stop();
                }
            }
            case END -> {
            }
        }
    }

    @Override
    public void frame(Minecraft client) {
        if (step != Step.FLIGHT || client.player == null) {
            return;
        }
        long now = System.nanoTime();
        if (count < frames.length) {
            frames[count++] = now;
        }
        // The game does not smooth the turns of the player: they are done here, for the next frame.
        Game.turn(client, Route.circle((now - since) / 1e9));
    }

    private boolean waited(Minecraft client, double seconds) {
        if (seconds > MOST_WAIT_S) {
            throw new IllegalStateException("el mundo no terminó de cargar en " + MOST_WAIT_S + " s: " + game.loaded() + " trozos");
        }
        return game.settled(client, 3);
    }

    private void go(Step next) {
        step = next;
        since = System.nanoTime();
        game.startWaiting();
    }

    private void result(String name, Object value) {
        results.add(value instanceof Double number ? String.format(Locale.ROOT, "%s %.4f", name, number) : name + " " + value);
    }

    /** What drew the world for real, and not what was asked for. */
    private void describe(Minecraft client) {
        Window window = client.getWindow();
        var device = RenderSystem.getDevice().getDeviceInfo();
        result("api", RenderSystem.getBackendDescription());
        result("gpu", device.name() + " (" + device.driverInfo() + ")");
        result("ventana", window.getWidth() + "x" + window.getHeight());
        result("pantalla_completa", client.options.fullscreen().get());
        result("wayland", window.isWayland());
        result("vista", client.options.renderDistance().get());
        result("simulacion", client.options.simulationDistance().get());
        result("graficos", client.options.graphicsPreset().get());
        result("trozos_cargados", game.loaded());
    }

    /** The moment of each frame, in nanoseconds, eight bytes each. */
    private void write(int drawn) throws IOException {
        try (var file = new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(folder.resolve("cuadros.bin"))))) {
            for (int index = 0; index < drawn; index++) {
                file.writeLong(frames[index]);
            }
        }
    }
}
