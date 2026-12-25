# CI/CD and EC2 deployment

The GitHub Actions workflow is `.github/workflows/ci-cd.yml`.

## Pipeline behavior

- Pull requests to `main` run backend Ruff, frontend ESLint and Vite build, and build both Docker images without publishing them.
- Pushes to `main` publish backend and frontend images to Docker Hub with the commit SHA and `latest` tags.
- EC2 deployment runs only when the repository variable `ENABLE_EC2_DEPLOY` is `true`.
- Deployment copies the production Compose file, pulls the tagged images, runs `alembic upgrade head`, then starts and health-checks both services.

## GitHub configuration

Add this repository variable:

| Variable | Value |
| --- | --- |
| `VITE_API_BASE_URL` | Public backend URL the browser can reach, such as `http://EC2_PUBLIC_IP:8000` |
| `DOCKERHUB_USERNAME` | Docker Hub username, for example `ashish731` |
| `ENABLE_EC2_DEPLOY` | Leave unset or `false` until EC2 and all deployment secrets are ready; then set to `true` |

Add these repository secrets before enabling deployment:

| Secret | Value |
| --- | --- |
| `EC2_HOST` | EC2 public IP or DNS name |
| `EC2_USER` | SSH user with Docker access |
| `EC2_SSH_PRIVATE_KEY` | Private key for that EC2 user |
| `EC2_KNOWN_HOSTS` | Verified SSH host key line for EC2 |
| `EC2_SSH_PORT` | SSH port; optional, defaults to `22` |
| `DOCKERHUB_TOKEN` | Docker Hub access token with read and write permissions |

The workflow uses `DOCKERHUB_TOKEN` to publish images and EC2 uses the same token to pull them.

## EC2 preparation

Install Docker Engine with the Docker Compose v2 plugin. Create `/opt/docs-copilot/backend.env` on EC2 and populate it with the backend production settings from `backend/.env.example`. Set `ALLOWED_ORIGINS` to the deployed frontend origin. Keep this file on EC2; do not commit it.

The EC2 security group must allow inbound SSH from the deployment runner and application traffic on ports `3000` and `8000` from the intended clients. The frontend build embeds `VITE_API_BASE_URL`, so update that variable and push again if the public API URL changes.

## Local image builds

From the repository root:

```powershell
docker build -t docs-copilot-backend:local .\backend
docker build --build-arg VITE_API_BASE_URL="http://localhost:8000" -t docs-copilot-frontend:local .\frontend
```
