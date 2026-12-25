# Contributing to Trading Pulse

Read the [project policies](README.md) and [roadmap](TODO.md). The repository has no open-source license. Ask the maintainer about permissions before proposing code or reusing the project.

For bugs, include the release, device type, expected behavior and reproducible steps with fictional prices. Report security concerns [privately](SECURITY.md).

## Review checklist

1. Keep changes focused. Use a branch and a clean Python 3.12 test environment with no credentials or real accounts.
2. Install requirements and browser dependencies following [Pulse checks](.github/workflows/check.yml). Run each offline test in its own process. Cover browser widths for UI changes.
3. Include a regression test. Explain any changes to authentication, permissions, data freshness, order behavior or risk limits.
4. Review the staged diff including binary files and embedded links. Never commit local configuration, databases, journals, secrets or real account screenshots.
5. Update the applicable user instructions and changelog. Include test results and rollback considerations in the pull request.

A passing test suite does not authorize a deployment or a live order.
