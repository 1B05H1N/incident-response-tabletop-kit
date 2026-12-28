# Security

This repository is for fictional tabletop exercises and local tooling. It must
not contain credentials, tokens, private keys, personal data, production
configuration, proprietary logs, or active indicators tied to a real
organization.

## Reporting a concern

If this repository is distributed through a managed platform, use that
platform's private security-reporting mechanism for a suspected vulnerability.
Do not open a public issue containing a reproducible exploit, secret, or
sensitive data. If no private channel is available, contact the repository
maintainer using an established private channel.

Include a minimal description, affected file or command, local reproduction
steps, expected result, and observed result. Do not include credentials or live
incident evidence.

## Safe use

The helper only reads local scenario JSON and writes a requested Markdown file.
It does not make network requests, execute scenario content, or interact with
systems. Review paths before running commands and treat generated packets as
drafts that require a human privacy review.
