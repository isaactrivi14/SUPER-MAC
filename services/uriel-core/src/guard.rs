// SPDX-License-Identifier: GPL-3.0-or-later
//! The cost guard (ADR-004): Uriel only talks to model servers on this PC or
//! on the local network, and only uses models from the allowlist. Nothing here
//! can be turned off from the configuration.

use std::fmt;
use std::net::{IpAddr, Ipv4Addr, Ipv6Addr, SocketAddr};

use reqwest::Url;

/// Why the guard refused a server or a model.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum GuardError {
    /// The address is not a valid http URL.
    BadUrl(String),
    /// TLS waits for phase A6, together with the optional free cloud.
    NotHttp(String),
    /// The server is outside this PC and the local network.
    NotLocal { host: String, addr: Option<IpAddr> },
    /// The host name does not resolve to any address.
    NoAddress(String),
    /// An Ollama «cloud» model, which runs outside this PC.
    CloudModel(String),
    /// A model that is not on the allowlist.
    NotAllowed(String),
}

impl fmt::Display for GuardError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            GuardError::BadUrl(url) => write!(f, "la dirección «{url}» no es válida"),
            GuardError::NotHttp(url) => write!(
                f,
                "la dirección «{url}» tiene que empezar por http://: el servidor de modelos va en tu PC o en tu red"
            ),
            GuardError::NotLocal {
                host,
                addr: Some(addr),
            } if host != &addr.to_string() => write!(
                f,
                "«{host}» apunta a {addr}, que no está en tu PC ni en tu red local: Uriel solo usa modelos locales y gratuitos"
            ),
            GuardError::NotLocal { host, .. } => write!(
                f,
                "«{host}» no está en tu PC ni en tu red local: Uriel solo usa modelos locales y gratuitos"
            ),
            GuardError::NoAddress(host) => write!(f, "no encuentro la dirección de «{host}»"),
            GuardError::CloudModel(model) => write!(
                f,
                "«{model}» es un modelo «cloud», que se ejecuta fuera de tu PC: Uriel no lo usa"
            ),
            GuardError::NotAllowed(model) => write!(
                f,
                "«{model}» no está en la lista blanca de modelos ([models] allow)"
            ),
        }
    }
}

impl std::error::Error for GuardError {}

/// Whether an address is on this PC or on the local network: loopback,
/// 10/8, 172.16/12, 192.168/16, link-local and IPv6 unique local addresses.
pub fn is_local_ip(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => is_local_v4(v4),
        IpAddr::V6(v6) => match v6.to_ipv4_mapped() {
            Some(v4) => is_local_v4(v4),
            None => is_local_v6(v6),
        },
    }
}

fn is_local_v4(ip: Ipv4Addr) -> bool {
    ip.is_loopback() || ip.is_private() || ip.is_link_local()
}

fn is_local_v6(ip: Ipv6Addr) -> bool {
    let first = ip.segments()[0];
    ip.is_loopback()
        // fc00::/7, unique local addresses.
        || (first & 0xfe00) == 0xfc00
        // fe80::/10, link-local addresses.
        || (first & 0xffc0) == 0xfe80
}

/// A model server that passed the guard.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LocalServer {
    /// The base URL, always ending in `/`.
    pub base: Url,
    /// For a host name: the name and the checked addresses it resolved to.
    /// The client connects to these addresses only.
    pub pinned: Option<(String, Vec<SocketAddr>)>,
}

/// Checks a server address. Host names are resolved here, and every address
/// they resolve to has to be local.
pub async fn check_server(base_url: &str) -> Result<LocalServer, GuardError> {
    let (base, host, port) = parse_server(base_url)?;
    if let Ok(ip) = host.parse::<IpAddr>() {
        if !is_local_ip(ip) {
            return Err(GuardError::NotLocal {
                host,
                addr: Some(ip),
            });
        }
        return Ok(LocalServer { base, pinned: None });
    }
    let addrs: Vec<SocketAddr> = tokio::net::lookup_host((host.as_str(), port))
        .await
        .map_err(|_| GuardError::NoAddress(host.clone()))?
        .collect();
    check_resolved(base, host, addrs)
}

/// The part of [`check_server`] that does not need the network.
fn check_resolved(
    base: Url,
    host: String,
    addrs: Vec<SocketAddr>,
) -> Result<LocalServer, GuardError> {
    if addrs.is_empty() {
        return Err(GuardError::NoAddress(host));
    }
    if let Some(public) = addrs.iter().find(|addr| !is_local_ip(addr.ip())) {
        return Err(GuardError::NotLocal {
            host,
            addr: Some(public.ip()),
        });
    }
    Ok(LocalServer {
        base,
        pinned: Some((host, addrs)),
    })
}

/// Parses `http://host[:port]/path` and returns the URL with a trailing `/`,
/// the host (without brackets) and the port.
fn parse_server(base_url: &str) -> Result<(Url, String, u16), GuardError> {
    let trimmed = base_url.trim();
    let mut url = Url::parse(trimmed).map_err(|_| GuardError::BadUrl(trimmed.to_string()))?;
    if url.scheme() != "http" {
        return Err(GuardError::NotHttp(trimmed.to_string()));
    }
    if url.cannot_be_a_base() || url.query().is_some() || url.fragment().is_some() {
        return Err(GuardError::BadUrl(trimmed.to_string()));
    }
    let host = url
        .host_str()
        .filter(|host| !host.is_empty())
        .ok_or_else(|| GuardError::BadUrl(trimmed.to_string()))?
        .trim_start_matches('[')
        .trim_end_matches(']')
        .to_string();
    let port = url.port_or_known_default().unwrap_or(80);
    if !url.path().ends_with('/') {
        let path = format!("{}/", url.path());
        url.set_path(&path);
    }
    Ok((url, host, port))
}

/// A model name as the allowlist compares it: trimmed, lowercase and without
/// the `:latest` tag.
pub fn normalize_model(name: &str) -> String {
    let name = name.trim().to_lowercase();
    match name.strip_suffix(":latest") {
        Some(base) => base.to_string(),
        None => name,
    }
}

/// Ollama «cloud» models run on someone else's servers. They carry «cloud» in
/// their tag (`:cloud`, `:120b-cloud`); any name with «cloud» in it is refused.
pub fn is_cloud_model(name: &str) -> bool {
    normalize_model(name).contains("cloud")
}

/// Checks a model against the allowlist. Cloud models are refused even when
/// the allowlist names them.
pub fn check_model(name: &str, allow: &[String]) -> Result<(), GuardError> {
    if is_cloud_model(name) {
        return Err(GuardError::CloudModel(name.trim().to_string()));
    }
    let wanted = normalize_model(name);
    if wanted.is_empty() || !allow.iter().any(|entry| normalize_model(entry) == wanted) {
        return Err(GuardError::NotAllowed(name.trim().to_string()));
    }
    Ok(())
}

/// The installed model to use: the first one of the allowlist, in its order,
/// that the server has. Returns the server's own spelling of the name.
pub fn pick_model<'a>(installed: &'a [String], allow: &[String]) -> Option<&'a str> {
    allow.iter().find_map(|entry| {
        installed
            .iter()
            .find(|name| check_model(name, std::slice::from_ref(entry)).is_ok())
            .map(String::as_str)
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn ip(text: &str) -> IpAddr {
        text.parse().unwrap()
    }

    #[test]
    fn local_addresses() {
        for text in [
            "127.0.0.1",
            "127.8.9.10",
            "10.0.2.2",
            "172.16.0.1",
            "172.31.255.254",
            "192.168.1.20",
            "169.254.10.1",
            "::1",
            "fd12:3456::1",
            "fc00::1",
            "fe80::1",
            "::ffff:192.168.1.5",
        ] {
            assert!(is_local_ip(ip(text)), "{text} should be local");
        }
    }

    #[test]
    fn public_and_special_addresses() {
        for text in [
            "1.1.1.1",
            "8.8.8.8",
            "172.32.0.1",
            "172.15.255.255",
            "192.169.0.1",
            "100.64.0.1",
            "0.0.0.0",
            "255.255.255.255",
            "224.0.0.1",
            "2606:4700::1111",
            "::",
            "::ffff:8.8.8.8",
            "64:ff9b::808:808",
            "ff02::1",
        ] {
            assert!(!is_local_ip(ip(text)), "{text} should not be local");
        }
    }

    #[tokio::test]
    async fn servers_by_address() {
        let server = check_server("http://127.0.0.1:11434/v1").await.unwrap();
        assert_eq!(server.base.as_str(), "http://127.0.0.1:11434/v1/");
        assert_eq!(server.pinned, None);

        let server = check_server(" http://[::1]:8080/v1/ ").await.unwrap();
        assert_eq!(server.base.as_str(), "http://[::1]:8080/v1/");

        let server = check_server("http://10.0.2.2:11434").await.unwrap();
        assert_eq!(server.base.as_str(), "http://10.0.2.2:11434/");
    }

    #[tokio::test]
    async fn public_servers_are_refused() {
        for url in ["http://1.1.1.1:11434/v1", "http://[2606:4700::1111]/v1"] {
            let err = check_server(url).await.unwrap_err();
            assert!(matches!(err, GuardError::NotLocal { .. }), "{url}: {err:?}");
            assert!(err.to_string().contains("locales y gratuitos"));
        }
    }

    #[tokio::test]
    async fn only_plain_http_urls() {
        for url in [
            "https://127.0.0.1:11434/v1",
            "ftp://127.0.0.1/",
            "file:///tmp/x",
        ] {
            let err = check_server(url).await.unwrap_err();
            assert!(matches!(err, GuardError::NotHttp(_)), "{url}: {err:?}");
        }
        for url in [
            "",
            "127.0.0.1:11434",
            "http://",
            "http://127.0.0.1/v1?x=1",
            "mailto:a@b",
        ] {
            assert!(check_server(url).await.is_err(), "{url} was accepted");
        }
    }

    #[tokio::test]
    async fn localhost_resolves_to_pinned_local_addresses() {
        let server = check_server("http://localhost:11434/v1").await.unwrap();
        let (host, addrs) = server.pinned.unwrap();
        assert_eq!(host, "localhost");
        assert!(!addrs.is_empty());
        assert!(
            addrs
                .iter()
                .all(|addr| addr.ip().is_loopback() && addr.port() == 11434)
        );
    }

    #[test]
    fn a_name_with_any_public_address_is_refused() {
        let (base, host, _) = parse_server("http://pc.lan:11434/v1").unwrap();
        let mixed = vec![
            SocketAddr::new(ip("192.168.1.5"), 11434),
            SocketAddr::new(ip("8.8.8.8"), 11434),
        ];
        let err = check_resolved(base.clone(), host.clone(), mixed).unwrap_err();
        assert_eq!(
            err,
            GuardError::NotLocal {
                host: "pc.lan".into(),
                addr: Some(ip("8.8.8.8"))
            }
        );
        assert!(err.to_string().contains("apunta a 8.8.8.8"));
        assert_eq!(
            check_resolved(base.clone(), host.clone(), vec![]).unwrap_err(),
            GuardError::NoAddress("pc.lan".into())
        );
        let local = vec![SocketAddr::new(ip("192.168.1.5"), 11434)];
        let server = check_resolved(base, host, local.clone()).unwrap();
        assert_eq!(server.pinned, Some(("pc.lan".into(), local)));
    }

    #[test]
    fn cloud_models_are_refused_even_if_allowed() {
        let allow = vec![
            "gpt-oss:120b-cloud".to_string(),
            "glm-5.3:cloud".to_string(),
        ];
        for name in [
            "gpt-oss:120b-cloud",
            "glm-5.3:cloud",
            "GLM-5.3:Cloud",
            "x:cloud:latest",
        ] {
            assert!(is_cloud_model(name), "{name}");
            assert!(matches!(
                check_model(name, &allow),
                Err(GuardError::CloudModel(_))
            ));
        }
    }

    #[test]
    fn the_allowlist_ignores_case_and_latest() {
        let allow = vec!["qwen3.5:4b".to_string(), "lucius-test".to_string()];
        assert!(check_model("qwen3.5:4b", &allow).is_ok());
        assert!(check_model(" Qwen3.5:4B ", &allow).is_ok());
        assert!(check_model("lucius-test:latest", &allow).is_ok());
        assert!(check_model("lucius-test", &allow).is_ok());
        assert_eq!(
            check_model("qwen3.5:9b", &allow),
            Err(GuardError::NotAllowed("qwen3.5:9b".into()))
        );
        assert!(check_model("", &allow).is_err());
        assert!(check_model("qwen3.5", &allow).is_err());
    }

    #[test]
    fn the_first_allowed_model_wins() {
        let allow: Vec<String> = ["qwen3.5:4b", "gemma4:e4b", "qwen3.5:0.8b"]
            .map(String::from)
            .to_vec();
        let installed: Vec<String> = [
            "llama9:70b",
            "Gemma4:E4B",
            "qwen3.5:0.8b",
            "qwen3.5:4b-cloud",
        ]
        .map(String::from)
        .to_vec();
        assert_eq!(pick_model(&installed, &allow), Some("Gemma4:E4B"));
        assert_eq!(pick_model(&installed[..1], &allow), None);
        assert_eq!(pick_model(&[], &allow), None);
    }
}
