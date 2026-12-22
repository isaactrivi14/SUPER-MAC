// SPDX-License-Identifier: GPL-3.0-or-later
//! A small parser for server-sent events, the format of streamed chat
//! completions. It keeps only the `data:` fields: one string per event.

/// Splits a byte stream into the data of each event. Bytes may arrive cut
/// anywhere, even inside a UTF-8 character.
#[derive(Debug, Default)]
pub struct SseParser {
    buffer: Vec<u8>,
    data: Option<String>,
}

/// The most a single line may hold, so that a broken server cannot make the
/// buffer grow without end.
pub const MAX_LINE: usize = 4 * 1024 * 1024;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LineTooLong;

impl SseParser {
    pub fn new() -> Self {
        Self::default()
    }

    /// Adds bytes and returns the data of every event they complete.
    pub fn push(&mut self, bytes: &[u8]) -> Result<Vec<String>, LineTooLong> {
        self.buffer.extend_from_slice(bytes);
        let mut events = Vec::new();
        let mut start = 0;
        while let Some(offset) = self.buffer[start..].iter().position(|&b| b == b'\n') {
            let end = start + offset;
            let line = &self.buffer[start..end];
            let line = line.strip_suffix(b"\r").unwrap_or(line);
            let line = String::from_utf8_lossy(line).into_owned();
            self.line(&line, &mut events);
            start = end + 1;
        }
        self.buffer.drain(..start);
        if self.buffer.len() > MAX_LINE {
            return Err(LineTooLong);
        }
        Ok(events)
    }

    /// Ends the stream: an event without its closing blank line still counts.
    pub fn finish(&mut self) -> Vec<String> {
        let mut events = Vec::new();
        if !self.buffer.is_empty() {
            let rest = std::mem::take(&mut self.buffer);
            let line = String::from_utf8_lossy(&rest);
            let line = line.strip_suffix('\r').unwrap_or(&line).to_string();
            self.line(&line, &mut events);
        }
        if let Some(data) = self.data.take() {
            events.push(data);
        }
        events
    }

    fn line(&mut self, line: &str, events: &mut Vec<String>) {
        if line.is_empty() {
            if let Some(data) = self.data.take() {
                events.push(data);
            }
            return;
        }
        // Comments start with a colon; other fields (event, id, retry) do not
        // matter for chat completions.
        let Some(value) = line.strip_prefix("data") else {
            return;
        };
        let value = match value.strip_prefix(':') {
            Some(value) => value.strip_prefix(' ').unwrap_or(value),
            None if value.is_empty() => "",
            None => return,
        };
        match &mut self.data {
            Some(data) => {
                data.push('\n');
                data.push_str(value);
            }
            None => self.data = Some(value.to_string()),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn events_end_with_a_blank_line() {
        let mut parser = SseParser::new();
        let events = parser
            .push(b"data: {\"a\":1}\n\ndata: {\"b\":2}\n\ndata: [DONE]\n\n")
            .unwrap();
        assert_eq!(events, vec!["{\"a\":1}", "{\"b\":2}", "[DONE]"]);
        assert!(parser.finish().is_empty());
    }

    #[test]
    fn bytes_can_be_cut_anywhere() {
        let stream = "data: {\"content\":\"canción\"}\r\n\r\n: keep-alive\n\ndata:sin espacio\n\n";
        let bytes = stream.as_bytes();
        for cut in 1..bytes.len() {
            let mut parser = SseParser::new();
            let mut events = parser.push(&bytes[..cut]).unwrap();
            events.extend(parser.push(&bytes[cut..]).unwrap());
            events.extend(parser.finish());
            assert_eq!(
                events,
                vec!["{\"content\":\"canción\"}", "sin espacio"],
                "cut at {cut}"
            );
        }
    }

    #[test]
    fn other_fields_and_comments_are_skipped() {
        let mut parser = SseParser::new();
        let events = parser
            .push(b"event: message\nid: 7\nretry: 100\n: comment\ndata: x\ndatax: no\n\n")
            .unwrap();
        assert_eq!(events, vec!["x"]);
    }

    #[test]
    fn several_data_lines_are_joined() {
        let mut parser = SseParser::new();
        assert_eq!(
            parser.push(b"data: a\ndata: b\ndata\n\n").unwrap(),
            vec!["a\nb\n"]
        );
    }

    #[test]
    fn the_last_event_may_lack_its_blank_line() {
        let mut parser = SseParser::new();
        assert!(parser.push(b"data: [DONE]").unwrap().is_empty());
        assert_eq!(parser.finish(), vec!["[DONE]"]);
    }

    #[test]
    fn endless_lines_are_refused() {
        let mut parser = SseParser::new();
        let chunk = vec![b'x'; 1024 * 1024];
        for _ in 0..4 {
            assert!(parser.push(&chunk).is_ok());
        }
        assert_eq!(parser.push(b"x"), Err(LineTooLong));
    }
}
