#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# First look at what the mod can use: it compiles the empty mod and shows the classes it will need.
# Usage: ensayo.sh WORK_DIR   (with Java 25)
set -uo pipefail
work="${1:?usage: ensayo.sh WORK_DIR}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$work"
gradle_version=9.9.4
gradle_sha256=b2e9488498a2495d12f499d55c9a16fc48b1961ef051d384e13276e333de9f9b
curl -fsSL -o "$work/gradle.zip" "https://services.gradle.org/distributions/gradle-$gradle_version-bin.zip"
sha256sum --check --quiet <<< "$gradle_sha256  $work/gradle.zip" || exit 1
unzip -q -o "$work/gradle.zip" -d "$work"
gradle="$work/gradle-$gradle_version/bin/gradle"

echo "== Versiones"
newest() { curl -fsSL "https://maven.fabricmc.net/net/fabricmc/$1/maven-metadata.xml" | grep -o '<version>[^<]*' | sed 's/<version>//' | grep -E "$2" | tail -n "${3:-6}"; }
echo "loom:"; newest fabric-loom '^1\.(19|20)'
echo "loader:"; newest fabric-loader '^0\.'
echo "api:"; newest fabric-api/fabric-api '26\.4'
java -version 2>&1

echo "== Compilar"
cp -r "$here/mod" "$work/mod"
cd "$work/mod" || exit 1
"$gradle" --no-daemon --console=plain build 2>&1 | tail -60

echo "== Archivos"
find ~/.gradle/caches "$work/mod/.gradle" -name '*.jar' \( -path '*minecraft*' -o -name 'fabric-*' \) -size +40k 2> /dev/null | head -80

jar="$(find ~/.gradle/caches "$work/mod/.gradle" -name 'minecraft-merged*.jar' -o -name 'minecraft-client-only*.jar' 2> /dev/null | grep -v sources | head -1)"
echo "== Clases de $jar"
list="$(unzip -Z1 "$jar" | grep '\.class$')"
grep -E 'net/minecraft/client/(Minecraft|Options|GraphicsPreset|InactivityFpsLimit)\.class|blaze3d/systems/[A-Za-z]*\.class|blaze3d/platform/Window\.class|worldselection/[A-Za-z]*\.class|server/ServerTickRateManager|gamerules/GameRules\.class|levelgen/WorldOptions\.class|world/level/LevelSettings|renderer/LevelRenderer\.class|storage/LevelStorageSource\.class|WorldPresets\.class|GraphicsApi|GpuBackend' <<< "$list" | sort | head -150
show() {
    for name in "$@"; do
        echo "-- $name"
        javap -cp "$jar" -public "$name" 2>&1 | cut -c1-260
    done
}
show net.minecraft.client.gui.screens.worldselection.WorldOpenFlows 'net.minecraft.world.level.LevelSettings' \
    net.minecraft.world.level.levelgen.WorldOptions net.minecraft.world.level.levelgen.presets.WorldPresets \
    net.minecraft.server.ServerTickRateManager net.minecraft.world.TickRateManager \
    com.mojang.blaze3d.systems.RenderSystem com.mojang.blaze3d.systems.GpuDevice com.mojang.blaze3d.systems.DeviceInfo \
    com.mojang.blaze3d.platform.Window net.minecraft.client.renderer.LevelRenderer net.minecraft.client.multiplayer.ClientChunkCache \
    net.minecraft.client.GraphicsPreset net.minecraft.client.InactivityFpsLimit
echo "-- net.minecraft.client.Minecraft"
javap -cp "$jar" -public net.minecraft.client.Minecraft | cut -c1-260 | grep -E 'getInstance|Window|Renderer|Server|player|level|stop|setScreen|createWorldOpenFlows|gameDirectory|options|getFps|isPaused|Overlay|isLevelRunning|schedule|execute|GameMode'
echo "-- net.minecraft.client.Options"
javap -cp "$jar" -public net.minecraft.client.Options | cut -c1-260 | grep -iE 'distance|vsync|fps|framerate|graphics|fullscreen|pause|save|preset|limit|tutorial|onboard|sound|api|backend'
echo "-- net.minecraft.server.MinecraftServer"
javap -cp "$jar" -public net.minecraft.server.MinecraftServer | cut -c1-260 | grep -iE 'tickRate|command|execute|overworld|getLevel|PlayerList|save|halt|Average|GameRules'
echo "-- net.minecraft.world.entity.Entity"
javap -cp "$jar" -public net.minecraft.world.entity.Entity | cut -c1-260 | grep -E 'void (setPos|snapTo|setYRot|setXRot|setDeltaMovement|absSnapTo|setOldPosAndRot|moveOrInterpolateTo)|xo|yo;|zo'
echo "-- net.minecraft.commands.Commands"
javap -cp "$jar" -public net.minecraft.commands.Commands | cut -c1-260 | grep -iE 'perform'

echo "== Fabric"
for module in fabric-rendering-v1 fabric-lifecycle-events-v1; do
    file="$(find ~/.gradle/caches "$work/mod/.gradle" -name "$module*.jar" 2> /dev/null | grep -v sources | head -1)"
    echo "$file"
    unzip -Z1 "$file" | grep -E 'level/|Level.*Events|ServerChunk|ClientTick|ClientLifecycle|ServerTick' | grep -v 'impl\|mixin' | head -60
    for name in $(unzip -Z1 "$file" | grep -E '/(LevelRenderEvents|ServerChunkEvents|ClientTickEvents|ClientLifecycleEvents|ServerTickEvents|LevelRenderContext|LevelTerrainRenderContext)[A-Za-z$]*\.class' | grep -v 'impl\|mixin' | sed 's/\.class$//; s|/|.|g'); do
        echo "-- $name"
        javap -cp "$file:$jar" -public "$name" 2>&1 | cut -c1-260
    done
done
