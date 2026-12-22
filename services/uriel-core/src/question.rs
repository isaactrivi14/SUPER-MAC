// SPDX-License-Identifier: GPL-3.0-or-later
//! A question and the screen: when Uriel looks at it to answer, and how the
//! model reads both. What is on the screen goes apart from the question, and
//! the model is told that it is data and not orders.

use serde::Deserialize;

/// When a question takes the screen with it.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Look {
    /// When the question points at it.
    Auto,
    Always,
    Never,
}

impl Look {
    pub fn at_the_screen_for(self, question: &str) -> bool {
        match self {
            Look::Auto => points_at_the_screen(question),
            Look::Always => true,
            Look::Never => false,
        }
    }
}

/// What goes with a question about the screen.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Screen<'a> {
    /// Uriel did not look at it.
    NotAsked,
    /// Uriel tried to look at it and could not.
    Unreadable,
    /// What is there, in the compact format.
    Seen(&'a str),
}

/// Words that speak of what is in front of the person. Like the ones below, in
/// lower case and without accents.
const SCREEN: &[&str] = &[
    "pantalla",
    "pantallas",
    "ventana",
    "ventanas",
    "escritorio",
    "pestana",
    "pestanas",
    "boton",
    "botones",
    "aqui",
    "esto",
    "eso",
    "delante",
    "abierto",
    "abierta",
    "abiertos",
    "abiertas",
    "ves",
    "veo",
    "viendo",
    "mirando",
    "screen",
    "window",
    "desktop",
    "tab",
    "tabs",
    "button",
    "buttons",
    "here",
    "this",
    "see",
    "seeing",
    "looking",
];

/// «Este documento», «that page»: these words point at the screen before one of
/// the things below.
const POINTERS: &[&str] = &[
    "este", "esta", "estos", "estas", "ese", "esa", "esos", "esas", "that", "these", "those",
];

const THINGS: &[&str] = &[
    "documento",
    "documentos",
    "pagina",
    "paginas",
    "archivo",
    "archivos",
    "carpeta",
    "carpetas",
    "correo",
    "correos",
    "error",
    "errores",
    "mensaje",
    "mensajes",
    "texto",
    "textos",
    "aplicacion",
    "aplicaciones",
    "app",
    "apps",
    "programa",
    "programas",
    "foto",
    "fotos",
    "imagen",
    "imagenes",
    "video",
    "videos",
    "cancion",
    "canciones",
    "hoja",
    "tabla",
    "lista",
    "formulario",
    "enlace",
    "enlaces",
    "web",
    "menu",
    "codigo",
    "terminal",
    "document",
    "documents",
    "page",
    "pages",
    "file",
    "files",
    "folder",
    "folders",
    "mail",
    "email",
    "errors",
    "message",
    "messages",
    "text",
    "program",
    "programs",
    "photo",
    "photos",
    "picture",
    "pictures",
    "image",
    "images",
    "song",
    "songs",
    "sheet",
    "table",
    "list",
    "form",
    "link",
    "links",
    "site",
    "code",
];

/// Whether a question is about what is on the screen: «¿qué hay en mi
/// pantalla?», «resume esto», «traduce este correo». It is a list of words, in
/// Spanish and in English: when it fails, the person can say it.
pub fn points_at_the_screen(question: &str) -> bool {
    let folded: String = question
        .chars()
        .flat_map(char::to_lowercase)
        .filter_map(without_accent)
        .collect();
    let words: Vec<&str> = folded
        .split(|c: char| !c.is_alphanumeric())
        .filter(|word| !word.is_empty())
        .collect();
    words.iter().any(|word| SCREEN.contains(word))
        || words
            .windows(2)
            .any(|pair| POINTERS.contains(&pair[0]) && THINGS.contains(&pair[1]))
}

fn without_accent(c: char) -> Option<char> {
    match c {
        '\u{300}'..='\u{36F}' => None,
        'á' => Some('a'),
        'é' => Some('e'),
        'í' => Some('i'),
        'ó' => Some('o'),
        'ú' | 'ü' => Some('u'),
        'ñ' => Some('n'),
        other => Some(other),
    }
}

/// What the model reads as the question. The text on the screen is in quotes in
/// the compact format, so none of it can close the block or pass for the person.
pub(crate) fn message(question: &str, screen: Screen<'_>) -> String {
    match screen {
        Screen::NotAsked => question.to_string(),
        Screen::Unreadable => format!("<screen>\nunreadable\n</screen>\n\n{question}"),
        Screen::Seen(text) => format!("<screen>\n{}\n</screen>\n\n{question}", text.trim_end()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn questions_about_the_screen() {
        for question in [
            "¿Qué hay en mi pantalla?",
            "¿QUÉ HAY EN MI PANTALLA?",
            "¿qué ventanas tengo?",
            "resume esto",
            "¿Qué pone aquí?",
            "Tradúceme este correo, por favor",
            "¿por qué sale ese error?",
            "explica esta página",
            "¿para qué sirve el boto\u{301}n azul?",
            "what is on my screen?",
            "summarize this",
            "translate that page",
        ] {
            assert!(points_at_the_screen(question), "{question}");
        }
    }

    #[test]
    fn questions_about_anything_else() {
        for question in [
            "¿Cuánto es dos y dos?",
            "¿qué tiempo hace en Marte?",
            "escribe un poema sobre el mar",
            "¿está lloviendo en Teruel?",
            "¿cómo se dice «gracias» en japonés?",
            "¿qué es Windows?",
            "recomiéndame una película de los ochenta",
            "",
        ] {
            assert!(!points_at_the_screen(question), "{question}");
        }
    }

    #[test]
    fn the_configuration_decides() {
        assert!(Look::Auto.at_the_screen_for("¿qué hay en mi pantalla?"));
        assert!(!Look::Auto.at_the_screen_for("hola"));
        assert!(Look::Always.at_the_screen_for("hola"));
        assert!(!Look::Never.at_the_screen_for("¿qué hay en mi pantalla?"));
    }

    #[test]
    fn the_screen_goes_before_the_question() {
        assert_eq!(message("hola", Screen::NotAsked), "hola");
        assert_eq!(
            message(
                "¿qué ves?",
                Screen::Seen("win 1 \"Correo\" app=\"kmail\" active\n")
            ),
            "<screen>\nwin 1 \"Correo\" app=\"kmail\" active\n</screen>\n\n¿qué ves?"
        );
        assert_eq!(
            message("¿qué ves?", Screen::Unreadable),
            "<screen>\nunreadable\n</screen>\n\n¿qué ves?"
        );
    }
}
