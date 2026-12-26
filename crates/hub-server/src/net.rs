//! The addresses of this PC in the home network.

use std::net::{IpAddr, Ipv4Addr, UdpSocket};

/// The home network addresses of this PC, the one of the usual route first. Empty without a network.
pub fn addresses() -> Vec<Ipv4Addr> {
    let mut found: Vec<Ipv4Addr> = if_addrs::get_if_addrs()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|interface| match interface.ip() {
            IpAddr::V4(ip) if ip.is_private() => Some(ip),
            _ => None,
        })
        .collect();
    found.sort_unstable();
    found.dedup();
    if let Some(usual) = usual_address() {
        // Virtual network cards (WSL, Hyper-V, a VPN) also have private addresses.
        found.sort_by_key(|ip| *ip != usual);
    }
    found
}

/// The address this PC uses towards the internet. Connecting a UDP socket only looks up the
/// route, nothing is sent; the target is an address reserved for documentation.
fn usual_address() -> Option<Ipv4Addr> {
    let socket = UdpSocket::bind((Ipv4Addr::UNSPECIFIED, 0)).ok()?;
    socket.connect((Ipv4Addr::new(192, 0, 2, 1), 9)).ok()?;
    match socket.local_addr().ok()?.ip() {
        IpAddr::V4(ip) => Some(ip),
        IpAddr::V6(_) => None,
    }
}

/// Whether a request comes from the home network or from this PC. A router that forwards the
/// port from the internet shows the sender's public address, and that is refused.
pub fn is_home(ip: IpAddr) -> bool {
    match ip.to_canonical() {
        IpAddr::V4(ip) => ip.is_private() || ip.is_loopback() || ip.is_link_local(),
        IpAddr::V6(ip) => ip.is_loopback() || ip.is_unique_local() || ip.is_unicast_link_local(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_home_addresses_are_let_in() {
        for home in ["192.168.1.7", "10.0.0.2", "172.20.1.1", "127.0.0.1", "169.254.3.4", "::1", "fd00::1", "::ffff:192.168.1.7"] {
            assert!(is_home(home.parse().unwrap()), "{home}");
        }
        for other in ["203.0.113.9", "8.8.8.8", "100.64.0.1", "2001:db8::1", "::ffff:8.8.8.8"] {
            assert!(!is_home(other.parse().unwrap()), "{other}");
        }
    }
}
