# Security Policy

## Reporting a vulnerability

If you find a security problem in this project, please report it privately
rather than opening a public issue. Include a description, the affected
version or commit, and reproduction steps if you have them. Expect a reply
within a few days.

## Scope

The following are in scope:

- The log writing path — the file writer, its rotation, and its permissions.
- The configuration parser and its validation.
- The capture adapters — anything that could cause the tool to record more
  than it claims to, or to write somewhere unintended.
- The tray and hotkey integration, if it could be used to execute something
  unintended.

## Out of scope

This is a security-education tool, and its transparency properties are
deliberate. The following are **not** vulnerabilities, and reports about them
will be closed:

- **Requests to add concealment features** — hiding the process, spoofing
  the process name, defeating antivirus or EDR, suppressing the tray icon.
  These turn the tool into spyware. The tray icon is the tool's visible
  indicator of running state and the project will not ship a way to remove
  it. Such a request is a feature request for a different, harmful project,
  not a bug report.
- **The fact that the tool records input at all.** That is its purpose.
- **The log containing passwords.** Global input hooks cannot distinguish a
  password field from ordinary text. This is documented prominently in the
  README, and the mitigation is to treat the log file as a secret of the
  highest sensitivity.
- **Reports that the tool works as documented.** If it records what it says
  it records, that is correct behaviour.

## Hardening notes

The project avoids these classes of problem by design:

- No network code, enforced by a test that scans every first-party module.
- No `subprocess`, no shell command construction, no `eval`.
- No admin rights required.
- Log files are excluded from version control.
