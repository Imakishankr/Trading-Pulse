# Security policy

## Report privately

Use [Report a vulnerability](https://github.com/Imakishankr/Trading-Pulse/security/advisories/new). Include the affected version or commit, expected behavior, impact and a safe reproduction using synthetic data. Avoid public issues for security reports.

Never include account identifiers, passwords, tokens, private keys, cookies, personal trading records, network addresses or unredacted logs. If a credential was disclosed, revoke it at the provider immediately. Removing it from the latest commit cannot revoke it.

## Supported code

Reports are welcome for main and the most recent release. Older versions may retain outdated deployment instructions. Review [changes](CHANGELOG.md) and the current source before deploying. No response-time guarantee is offered.

## Operating safely

- Keep the service on loopback and restrict the HTTPS relay to trusted devices. Verify the certificate fingerprint privately.
- Keep local environments, databases, backups, exports and TLS keys outside Git. Never run public pull request code with production data or broker credentials.
- Leave live trading disarmed when testing. If order state is uncertain, verify it directly with the broker before restarting.
- Use a separate test instance for security checks. Do not test against other users, real accounts, broker endpoints or production infrastructure.
