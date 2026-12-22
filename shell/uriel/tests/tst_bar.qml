// SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
// SPDX-License-Identifier: GPL-3.0-or-later
import Lucius.UrielBar
import QtQuick
import QtTest

/// The bar as people use it: keyboard, pointer, texts and whether everything can be read.
Item {
    id: root

    width: bar.implicitWidth
    height: bar.implicitHeight

    BarController {
        id: controller
    }

    // The worst that can be behind the glass: white.
    Rectangle {
        id: wall

        anchors.fill: parent
        color: "white"

        Bar {
            id: bar

            anchors.fill: parent
            controller: controller
            reducedMotion: false
        }
    }

    TestCase {
        id: test

        name: "Bar"
        when: windowShown

        SignalSpy {
            id: submitted

            target: controller
            signalName: "submitted"
        }

        SignalSpy {
            id: microphone

            target: controller
            signalName: "microphonePressed"
        }

        function init() {
            controller.state = BarController.Hidden;
            controller.controls = ["ask", "add", "context", "microphone"];
            controller.state = BarController.Idle;
            bar.text = "";
            submitted.clear();
            microphone.clear();
        }

        function part(name: string): Item {
            return findChild(bar, name);
        }

        function test_enter_sends_the_question() {
            for (const key of "hola") {
                keyClick(key);
            }
            compare(bar.text, "hola");
            keyClick(Qt.Key_Return);
            compare(submitted.count, 1);
            compare(submitted.signalArguments[0][0], "hola");
            compare(bar.text, "");
        }

        function test_nothing_to_send() {
            keyClick(Qt.Key_Space);
            keyClick(Qt.Key_Return);
            compare(submitted.count, 0);
        }

        function test_the_question_stays_when_nobody_answers() {
            controller.controls = [];
            const hint = part("hint");
            verify(!hint.visible);
            bar.text = "hola";
            keyClick(Qt.Key_Return);
            compare(submitted.count, 0);
            compare(bar.text, "hola");
            tryVerify(() => hint.visible && hint.text === "Uriel todavía no responde desde aquí");
            keyClick("x");
            verify(!hint.visible, "it goes away when typing");
        }

        function test_hint_of_a_button() {
            const hint = part("hint");
            mouseMove(part("microphone"));
            verify(!hint.visible, "not at once");
            tryVerify(() => hint.visible, 2000);
            compare(hint.text, "Hablar");
            controller.controls = [];
            compare(hint.text, "Hablar (todavía no disponible)");
            mouseMove(part("field"));
            verify(!hint.visible);
        }

        function test_thinking_does_not_take_text() {
            controller.state = BarController.Thinking;
            keyClick("a");
            compare(bar.text, "");
            verify(!part("microphone").enabled);
        }

        function test_escape() {
            controller.state = BarController.Thinking;
            keyClick(Qt.Key_Escape);
            compare(controller.state, BarController.Idle);
            keyClick(Qt.Key_Escape);
            compare(controller.state, BarController.Hidden);
        }

        function test_the_draft_is_kept() {
            bar.text = "medio escrito";
            controller.toggle();
            controller.toggle();
            compare(bar.text, "medio escrito");
            // Selected, so that typing starts a new question.
            keyClick("x");
            compare(bar.text, "x");
        }

        function test_buttons() {
            mouseClick(part("microphone"));
            compare(microphone.count, 1);
            controller.state = BarController.Listening;
            mouseClick(part("close"));
            compare(controller.state, BarController.Idle);
            mouseClick(part("close"));
            compare(controller.state, BarController.Hidden);
        }

        function test_buttons_without_an_answer() {
            controller.controls = [];
            mouseClick(part("microphone"));
            compare(microphone.count, 0);
            for (const name of ["add", "context", "microphone"]) {
                verify(!part(name).enabled, name);
            }
            verify(part("close").enabled);
        }

        function test_tab_reaches_every_button() {
            const reached = [];
            for (let i = 0; i < 4; i++) {
                keyClick(Qt.Key_Tab);
                const name = ["add", "context", "microphone", "close"].find(name => part(name).activeFocus);
                verify(name !== undefined, `${i}`);
                verify(part(name).visualFocus, `${name} shows the focus`);
                reached.push(name);
            }
            compare(reached.sort().join(" "), "add close context microphone");
            keyClick(Qt.Key_Tab);
            keyClick("a");
            compare(bar.text, "a", "the field gets the focus back");
        }

        function test_names_for_screen_readers() {
            for (const name of ["add", "context", "microphone", "close"]) {
                verify(part(name).Accessible.name.length > 0, name);
                compare(part(name).Accessible.role, Accessible.Button, name);
            }
            compare(part("close").Accessible.name, "Cerrar");
            controller.state = BarController.Thinking;
            compare(part("close").Accessible.name, "Cancelar");
            compare(part("field").placeholder, "Pensando…");
        }

        function luminance(red: real, green: real, blue: real): real {
            const [r, g, b] = [red, green, blue].map(value => {
                const v = value / 255;
                return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
            });
            return 0.2126 * r + 0.7152 * g + 0.0722 * b;
        }

        /// The brightest point of the glass inside a rectangle.
        function brightest(image, area: rect): real {
            let most = 0;
            for (let y = area.y; y < area.y + area.height; y += 2) {
                for (let x = area.x; x < area.x + area.width; x += 4) {
                    most = Math.max(most, luminance(image.red(x, y), image.green(x, y), image.blue(x, y)));
                }
            }
            return most;
        }

        function test_everything_can_be_read_data() {
            return [
                { tag: "idle", mode: BarController.Idle, level: 0 },
                { tag: "listening, silence", mode: BarController.Listening, level: 0 },
                { tag: "listening, loudest", mode: BarController.Listening, level: 1 },
                { tag: "thinking", mode: BarController.Thinking, level: 0 }
            ];
        }

        /// WCAG 2.2: 4.5:1 for the text and 3:1 for the glyphs, over white and at every moment.
        function test_everything_can_be_read(data) {
            if (bar.GraphicsInfo.api === GraphicsInfo.Software) {
                skip("the software renderer does not draw shaders");
            }
            controller.state = data.mode;
            controller.level = data.level;
            const parts = ["add", "context", "field", "microphone", "close"].map(part);
            const centre = bar.pill.y + bar.pill.height / 2;
            const field = part("field");
            const text = Qt.rect(field.x, centre - 11, field.width, 22);
            const glyphs = ["add", "context", "microphone", "close"].map(name => Qt.rect(part(name).x + 10, centre - 10, 20, 20));
            const edge = Qt.rect(field.x, bar.pill.y + bar.pill.height - 4, field.width, 2);
            const placeholder = luminance(0xdb, 0xe6, 0xfb);
            let worstText = 21;
            let worstGlyph = 21;
            let light = 0;
            for (const item of parts) {
                item.opacity = 0;
            }
            for (let i = 0; i < 40; i++) {
                for (let j = 0; j < 20; j++) {
                    bar.motion.advance(20);
                }
                const image = grabImage(wall);
                worstText = Math.min(worstText, (placeholder + 0.05) / (brightest(image, text) + 0.05));
                for (const area of glyphs) {
                    worstGlyph = Math.min(worstGlyph, 1.0 / (brightest(image, area) + 0.05));
                }
                light = Math.max(light, brightest(image, edge) / brightest(image, Qt.rect(field.x, bar.pill.y + 6, 4, 2)));
            }
            for (const item of parts) {
                item.opacity = 1;
            }
            console.info(`text ${worstText.toFixed(2)}:1, glyphs ${worstGlyph.toFixed(2)}:1, light ×${light.toFixed(1)}`);
            verify(light > 1.5, "there is light at the bottom");
            verify(worstText >= 4.5, `text ${worstText.toFixed(2)}:1`);
            verify(worstGlyph >= 3, `glyphs ${worstGlyph.toFixed(2)}:1`);
        }
    }
}
