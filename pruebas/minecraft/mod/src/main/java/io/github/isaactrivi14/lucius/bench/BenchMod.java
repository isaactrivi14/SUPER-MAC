// SPDX-License-Identifier: GPL-3.0-or-later
package io.github.isaactrivi14.lucius.bench;

import net.fabricmc.api.ClientModInitializer;

/** Goes through the world of the tests and writes down when each frame was drawn. */
public final class BenchMod implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        System.out.println("PRUEBAS mod");
    }
}
