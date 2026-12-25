# Pulse deployment record

Verified on 21 December 2026 against [v0.3.0](https://github.com/Imakishankr/Trading-Pulse/releases/tag/v0.3.0). All 17 application, version, dependency and systemd files checked on the VM matched the source checkout. This is a configuration checkpoint. The service was left running.

| Component | Configuration |
| --- | --- |
| Guest | Ubuntu Server 24.04 LTS on VMware Workstation, NAT |
| Service | [pulse.service](../pulse.service), active and enabled at boot, account pulse, Asia/Kolkata |
| Private desk | VM loopback TCP 8770 forwarded by SSH to Windows loopback TCP 8771 |
| Authentication | One locally configured owner. No public registration. Sessions expire after eight hours or a service restart. |
| Mobile relay | Windows Ethernet, TCP 8780, public charts only, trusted DHCP /24, firewall profiles Private and Public |
| Trading | Public paper mode by default. Keep live arming blank during recovery. |

## Restore Windows connectivity

The current computer keeps the exact addresses and SSH username in deployment/windows.local.json. Copy that file privately to a replacement host or copy windows.example.json to windows.local.json and fill in the five fields. The example addresses are placeholders. Install Python 3.12 and OpenSSH, verify the VM host key and configure your own SSH login first.

From the repository root in PowerShell, verify the profile and start the private tunnel.

    .\deployment\Windows.ps1 -Action Check
    .\deployment\Windows.ps1 -Action Tunnel

Keep that terminal open. Visit http://127.0.0.1:8771/ and sign in. Skip these startup steps when the existing shortcuts are running.

If restoring mobile access on a new Windows host, review the addresses and run the Firewall action once as administrator. It creates the inbound rule only when absent. Run Mobile in a separate, non-elevated terminal using the same Python installation.

    .\deployment\Windows.ps1 -Action Firewall
    .\deployment\Windows.ps1 -Action Mobile

Open the configured Windows LAN address on port 8780. Every device on the allowed subnet can read those public charts. The private desk remains behind SSH.

## What Git cannot restore

The VM stores its login record in /var/lib/pulse/owner.json, watchlists and paper journal in /var/lib/pulse/pulse.json, and broker settings in /etc/pulse.env. Keep these and SSH private keys outside Git. A fresh installation requires owner setup. See [account recovery and installation](../README.md). The Windows profile backup contains no passwords and cannot recover a lost passphrase.
