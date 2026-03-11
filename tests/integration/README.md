# Integration Test Path

Run the docker-based end-to-end test with:

```bash
./scripts/integration-test.sh
```

This brings up PostgreSQL, Redis, API, and worker, submits a real check job, and waits until the worker stores results.
