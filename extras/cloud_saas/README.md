# Optional Cloud & Enterprise SaaS Workspace

This directory contains optional, server-side and enterprise-only modules quarantined from the local-first desktop runtime (`nexus-ai`):

- `nexus_cloud_backend/` — FastAPI billing, auth, webhook, and marketplace API server
- `nexus_billing/` — Optional client-side license verification & metering helpers
- `nexus_enterprise/` — Optional SAML/OAuth SSO, policy engine, and SIEM exporter
- `docker-compose.yml` — PostgreSQL + Redis + cloud backend dev stack

None of these modules are imported by the desktop entrypoint (`main.py`), bundled into `NexusAI.spec`, or required in root `requirements.txt`.

## Running Cloud SaaS Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```
