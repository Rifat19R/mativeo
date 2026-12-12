# Security policy

## Reporting a vulnerability

Please **do not open a public issue** for a security problem.

Report it privately through GitHub: **Security → Report a vulnerability** on this repository. You will receive an answer as soon as possible. Please allow time for a fix before any public disclosure.

## Scope

In scope:

- the MATIVEO server (`server.py`, `simulation/`);
- the public demo at https://rifatkh19r-mativeo.hf.space;
- the deployment workflows in `.github/workflows/`.

Out of scope:

- the scientific accuracy of engine results (please open a normal issue);
- denial-of-service through ordinary heavy use of the free demo;
- vulnerabilities in third-party engines (report them to their projects).

## Supported version

Only the latest commit on `main`, which is what the live demo runs, receives security fixes.
