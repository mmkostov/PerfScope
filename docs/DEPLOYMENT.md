# Deployment Guide

## 1. Provision VPS Infrastructure

Use Terraform (Hetzner example):

```bash
cd infra/terraform/envs/prod
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
terraform apply
```

Save output IP addresses for app/data/monitoring nodes.

## 2. Bootstrap Servers with Ansible

Edit `infra/ansible/inventory/hosts.yml` with the VPS IPs.

```bash
cd infra/ansible
ansible-playbook playbooks/bootstrap.yml
```

## 3. Deploy Services

Create `.env` in repo root from `.env.example` and set production secrets.

Option A: Single host / full stack

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

Option B: 3-node split deployment

Data node:

```bash
docker compose -f infra/docker/compose.data.yml up -d
```

App node:

```bash
docker compose -f infra/docker/compose.app.yml up -d --build
```

Monitoring node:

```bash
docker compose -f infra/docker/compose.monitoring.yml up -d
```

## 4. Configure TLS

Place certificates in `infra/nginx/certs/`:

- `fullchain.pem`
- `privkey.pem`

Then reload nginx:

```bash
docker compose -f docker-compose.prod.yml restart nginx
```

## 5. Verify Deployment

- App: `https://<app-host>/`
- API health: `https://<app-host>/api/health`
- Prometheus: `http://<monitoring-host>:9090`
- Grafana: `http://<monitoring-host>:3001`
- Alertmanager: `http://<monitoring-host>:9093`

## 6. Run Post-Deploy Integration Test

```bash
./scripts/integration-test.sh
```
