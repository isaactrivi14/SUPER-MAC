// SPDX-License-Identifier: GPL-3.0-or-later
package io.github.isaactrivi14.lucius.bench;

import net.minecraft.client.GraphicsPreset;
import net.minecraft.client.InactivityFpsLimit;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Options;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.tutorial.TutorialSteps;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

/** Makes the world that both systems fly over, and the options that both use. It is done once. */
final class WorldMaker implements BenchMod.Script {
    /** Seconds of the flight between two stops: from each one the next is well inside the view. */
    private static final double STOP = 8;
    /** Seen from a stop: more than from the flight, that passes between one and the next. */
    private static final int WIDER = Route.VIEW_DISTANCE + 4;
    private static final int STEPS_TO_SAVE = 100;

    private final Game game = new Game();
    private boolean asked;
    private boolean ruled;
    private double seconds;
    private int saving;

    @Override
    public void tick(Minecraft client) {
        if (!client.isGameLoadFinished()) {
            return;
        }
        if (!asked) {
            asked = true;
            options(client.options);
            client.options.renderDistance().set(WIDER);
            var difficulty = new LevelSettings.DifficultySettings(Difficulty.NORMAL, false, false);
            client.createWorldOpenFlows().createFreshLevel("pruebas",
                new LevelSettings("pruebas", GameType.SPECTATOR, difficulty, true, WorldDataConfiguration.DEFAULT),
                new WorldOptions(Route.SEED, true, false), WorldPresets::createNormalWorldDimensions, new TitleScreen());
            return;
        }
        if (!Game.inWorld(client)) {
            return;
        }
        if (!ruled) {
            ruled = true;
            // The same light and the same sky in each repetition.
            for (String text : new String[] {"gamerule advance_time false", "gamerule advance_weather false", "weather clear", "time set 6000"}) {
                Game.command(client, text);
            }
            Game.jump(client, Route.circle(0));
            game.startWaiting();
            return;
        }
        double lap = 2 * Math.PI * Route.RADIUS / 20;
        if (saving > 0) {
            if (--saving == 0) {
                BenchMod.say("fin");
                client.stop();
            }
        } else if (Game.near(client, Route.circle(seconds)) && game.settled(client, 2)) {
            BenchMod.say("hecho " + Math.round(seconds) + " de " + Math.round(lap) + ": " + game.loaded() + " trozos");
            seconds += STOP;
            if (seconds < lap + STOP) {
                Game.jump(client, Route.circle(seconds));
            } else {
                seconds = 0;
                client.options.renderDistance().set(Route.VIEW_DISTANCE);
                client.options.save();
                Game.jump(client, Route.circle(0));
                Game.command(client, "save-all flush");
                saving = STEPS_TO_SAVE;
            }
            game.startWaiting();
        }
    }

    /** As a person would leave them to play well, and nothing that stops a game that nobody touches. */
    private static void options(Options options) {
        options.applyGraphicsPreset(GraphicsPreset.FANCY);
        options.renderDistance().set(Route.VIEW_DISTANCE);
        options.simulationDistance().set(Route.SIMULATION_DISTANCE);
        options.enableVsync().set(false);
        options.framerateLimit().set(Options.UNLIMITED_FRAMERATE_CUTOFF);
        options.inactivityFpsLimit().set(InactivityFpsLimit.MINIMIZED);
        options.fullscreen().set(true);
        options.getSoundSourceOptionInstance(SoundSource.MASTER).set(0.0);
        options.pauseOnLostFocus = false;
        options.onboardAccessibility = false;
        options.tutorialStep = TutorialSteps.NONE;
        options.save();
    }
}
