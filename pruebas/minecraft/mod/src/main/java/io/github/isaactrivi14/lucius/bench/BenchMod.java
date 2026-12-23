// SPDX-License-Identifier: GPL-3.0-or-later
package io.github.isaactrivi14.lucius.bench;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;

/**
 * Goes through the world of the performance tests by itself. With -Dlucius.pruebas=FOLDER it reads
 * FOLDER/recorrido.properties, does what it says and leaves what it measured in that folder.
 * Without it, the mod does nothing.
 */
public final class BenchMod implements ClientModInitializer {
    /** What the two orders share: something to do at each step of the game and at each frame. */
    interface Script {
        void tick(Minecraft client) throws IOException;

        default void frame(Minecraft client) {
        }
    }

    @Override
    public void onInitializeClient() {
        String folder = System.getProperty("lucius.pruebas");
        if (folder == null) {
            return;
        }
        Script script = script(Path.of(folder));
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            try {
                script.tick(client);
            } catch (IOException | RuntimeException error) {
                // Nobody is looking: the runner reads this line, and the game closes.
                say("error " + error);
                error.printStackTrace();
                client.stop();
            }
        });
        LevelRenderEvents.END_MAIN.register(context -> script.frame(Minecraft.getInstance()));
    }

    private static Script script(Path folder) {
        Properties settings = new Properties();
        try (var file = Files.newBufferedReader(folder.resolve("recorrido.properties"))) {
            settings.load(file);
        } catch (IOException error) {
            throw new IllegalStateException(error);
        }
        return switch (settings.getProperty("orden")) {
            case "crear" -> new WorldMaker();
            case "medir" -> new Tour(folder, settings);
            default -> throw new IllegalArgumentException("orden");
        };
    }

    /** A line for whoever started the game. */
    static void say(String text) {
        System.out.println("PRUEBAS " + text);
        System.out.flush();
    }
}
