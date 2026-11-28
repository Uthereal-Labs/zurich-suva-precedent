# Deploy to Azure Container Apps

This directory defines the app (database, API, web) on Azure Container Apps. It uses the same images as
`compose.yaml` (`infra/app/api.Dockerfile`, `infra/app/web.Dockerfile`) and the same Caddyfile.

## Status

| Check | Result |
| --- | --- |
| `bicep lint` and `bicep build` of `main.bicep` | Pass, no warnings. |
| `caddy validate` of `infra/app/Caddyfile`, with `SUVA_AUTH` on and off | Pass. |
| The local stack (`compose.yaml`) with the changed Caddyfile | Works: the default upstream is still `api:8800`. |
| A deployment to Azure | Not tested. Nobody ran `main.bicep` or `containerapp.yaml` against an Azure subscription. Expect to fix small errors on the first run. |

## Files

| File | Purpose |
| --- | --- |
| `main.bicep` | Creates all Azure resources: the apps `suva-web` and `suva-api` and the job `suva-db-load`. |
| `containerapp.yaml` | One Container App `suva-app` with the containers `web` and `api` in one replica, for an environment that exists. |

## Azure resources

`main.bicep` creates these resources in one resource group:

| Resource | Role |
| --- | --- |
| Log Analytics workspace | Collects container logs from the Managed Environment. |
| User-Assigned Managed Identity | Pulls container images from ACR with the `AcrPull` role (no registry passwords). |
| Azure Container Registry | Stores the `suva-api` and `suva-web` images. |
| Storage Account and `suva-data` file share | Stores the pipeline files mounted at `/app/data`. |
| Azure Database for PostgreSQL 17 Flexible Server | Hosts the `suva` database. |
| Container Apps Managed Environment | Runs the Container Apps and mounts `suva-data`. |
| `suva-api` Container App | Runs FastAPI and the FX harness on internal port `8800` (`minReplicas: 1`, `maxReplicas: 1`). |
| `suva-web` Container App | Runs Caddy behind the external HTTPS ingress (target port `80`) and sends `/api/*` to `suva-api`. |
| `suva-db-load` Container App Job | Runs `python -m suva.db.load /app/data` on manual trigger. |

## Security notes

| Item | Fact |
| --- | --- |
| Secrets | `main.bicep` takes the passwords and the API key as `@secure()` parameters and stores them as Container Apps secrets. Do not write them into a file in git. |
| `containerapp.yaml` | You write the secret values into the file. Keep the filled copy out of git. |
| PostgreSQL network | The server has a public endpoint with the firewall rule "allow Azure services". Every Azure customer can reach the port; the password protects the database. For production, use a virtual network and private access. |
| Basic auth | With `suvaAuth=on`, set `suvaAuthUser` and `suvaAuthHash` (`caddy hash-password`). The web app has the default TCP probes, so the probes work with basic auth. |

## Environment variables and secrets

Set these values when you deploy:

| Name | Storage | Purpose |
| --- | --- | --- |
| `SUVA_DATABASE_URL` | ACA secret (`suva-database-url`) | PostgreSQL connection string (`postgresql+psycopg://...`). |
| `LLM_API_KEY` | ACA secret (`llm-api-key`) | API key for the Apertus endpoint. |
| `LLM_NAME` | Environment variable | Model identifier (for example `apertus-v1-5-70b`). |
| `LLM_BASE_URL` | Environment variable | OpenAI-compatible base URL. |
| `SUVA_LAW_WATCH` | Environment variable | `on` refreshes Fedlex and parliamentary data on start and every 24 hours. |
| `FX_PROTOCOL` | Environment variable | Harness wire protocol (`openai-chat-completions`). |
| `FX_SYSTEM_MESSAGES` | Environment variable | System message mode (`merged`). |
| `FX_EFFORT` | Environment variable | Reasoning effort (`low`). |
| `SUVA_SITE` | Environment variable | Caddy site address (`:80`). |
| `SUVA_API_UPSTREAM` | Environment variable | API upstream host (`suva-api` in `main.bicep`, `localhost:8800` in `containerapp.yaml`). |
| `SUVA_AUTH` | Environment variable | Optional Caddy basic authentication (`on` or `off`). |
| `SUVA_AUTH_USER` | Environment variable | Shared basic auth username when `SUVA_AUTH` is `on`. |
| `SUVA_AUTH_HASH` | ACA secret (`suva-auth-hash`) | Bcrypt hash for `SUVA_AUTH_USER` when `SUVA_AUTH` is `on`. |

## Prerequisites

1. Install the Azure CLI (`az`) and Docker with `buildx`.
2. Sign in and create a resource group:

```bash
az login
az group create --name <RESOURCE_GROUP> --location <AZURE_LOCATION>
```

3. Obtain the pipeline files in `data/` locally (see [infra/app/README.md](../app/README.md)).

## Provision registry and storage

Deploy `main.bicep` with `deployApps=false` first so ACR, storage, and PostgreSQL exist before you push images:

```bash
az deployment group create \
  --resource-group <RESOURCE_GROUP> \
  --template-file infra/azure/main.bicep \
  --parameters deployApps=false \
               postgresAdminPassword='<POSTGRES_ADMIN_PASSWORD>'
```

Read the outputs for the next steps:

```bash
ACR_LOGIN_SERVER=$(az deployment group show --resource-group <RESOURCE_GROUP> --name main --query properties.outputs.acrLoginServer.value -o tsv)
STORAGE_ACCOUNT=$(az deployment group show --resource-group <RESOURCE_GROUP> --name main --query properties.outputs.storageAccountName.value -o tsv)
```

## Build and push images

Azure Container Apps runs `linux/amd64` containers. Build both images with the pinned `FX_REVISION` and push them to ACR:

```bash
ACR_NAME="${ACR_LOGIN_SERVER%%.*}"
TAG=$(git rev-parse --short HEAD)

az acr login --name "$ACR_NAME"

docker buildx build \
  --platform linux/amd64 \
  --build-arg "FX_REVISION=$(make -s fx-revision)" \
  -f infra/app/api.Dockerfile \
  -t "$ACR_LOGIN_SERVER/suva-api:$TAG" \
  --push .

docker buildx build \
  --platform linux/amd64 \
  -f infra/app/web.Dockerfile \
  -t "$ACR_LOGIN_SERVER/suva-web:$TAG" \
  --push .
```

## Upload data to Azure Files

Copy the local `data/` directory into the `suva-data` file share:

```bash
STORAGE_KEY=$(az storage account keys list --resource-group <RESOURCE_GROUP> --account-name "$STORAGE_ACCOUNT" --query '[0].value' -o tsv)

az storage file upload-batch \
  --account-name "$STORAGE_ACCOUNT" \
  --account-key "$STORAGE_KEY" \
  --destination suva-data \
  --source data
```

## Deploy with Bicep

Deploy the Container Apps and the database load job:

```bash
az deployment group create \
  --resource-group <RESOURCE_GROUP> \
  --template-file infra/azure/main.bicep \
  --parameters imageTag="$TAG" \
               postgresAdminPassword='<POSTGRES_ADMIN_PASSWORD>' \
               llmApiKey='<LLM_API_KEY>' \
               llmName='<LLM_NAME>' \
               llmBaseUrl='<LLM_BASE_URL>'
```

Print the public web URL:

```bash
az deployment group show \
  --resource-group <RESOURCE_GROUP> \
  --name main \
  --query properties.outputs.webUrl.value -o tsv
```

## Load the database

Start the manual job to upsert `/app/data` into PostgreSQL:

```bash
az containerapp job start \
  --name suva-db-load \
  --resource-group <RESOURCE_GROUP>
```

Check the execution status:

```bash
az containerapp job execution list \
  --name suva-db-load \
  --resource-group <RESOURCE_GROUP> \
  --output table
```

## Deploy with standalone YAML

Use `infra/azure/containerapp.yaml` when you already have an environment, ACR, identity, PostgreSQL database, and `suva-data` mount. It runs `web` and `api` in one app (`suva-app`) with `SUVA_API_UPSTREAM=localhost:8800`.

1. Replace every `<PLACEHOLDER>` in `infra/azure/containerapp.yaml`.
2. Create the Container App:

```bash
az containerapp create \
  --name suva-app \
  --resource-group <RESOURCE_GROUP> \
  --yaml infra/azure/containerapp.yaml
```

3. Update an existing app with new settings or image tags:

```bash
az containerapp update \
  --name suva-app \
  --resource-group <RESOURCE_GROUP> \
  --yaml infra/azure/containerapp.yaml
```
