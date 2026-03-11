# Operations Runbook

## Health Checks

- API liveness: `/api/health`
- API readiness: `/api/ready`
- Worker metrics endpoint: `:9101/metrics`
- Nginx liveness: `/healthz`

## Core Alerts

- API down / worker down
- API p95 latency above 1s
- Queue depth above threshold
- Excessive failed jobs
- Sustained CPU and disk pressure

## Incident Triage

1. Confirm service health endpoints.
2. Inspect queue depth in Grafana.
3. Check API and worker logs.
4. Validate Redis/Postgres exporters are up.
5. Scale worker replicas if backlog grows.

## Useful Commands

```bash
docker compose ps
docker compose logs -f api worker
docker compose exec redis redis-cli LLEN rq:queue:website_checks
docker compose exec postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c 'select count(*) from checks;'
```

## Rollback

If deployment introduces regressions:

1. Checkout previous git tag/commit.
2. Rebuild and restart with previous image source.
3. Verify health and metrics.

```bash
git checkout <previous-tag>
docker compose -f docker-compose.prod.yml up -d --build
```
