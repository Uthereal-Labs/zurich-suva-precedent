# Run the app on one host

`compose.yaml` (repository root) runs the whole app: Postgres, the API and the web app (Caddy serves the built app
and sends `/api` to the API). The same file runs on a laptop and on a server, for example one EC2 instance.
[`../azure/README.md`](../azure/README.md) defines the same images on Azure Container Apps (not tested on Azure).

| Service | Image | Port |
| --- | --- | --- |
| `db` | Postgres 17.6, volume `db` | 5432, on 127.0.0.1 only |
| `api` | `infra/app/api.Dockerfile`, with the FX harness runner built at `FX_REVISION` (the app assistant); applies the migrations at start; reads `./data` | inside the network only |
| `web` | `infra/app/web.Dockerfile` (Caddy) | `SUVA_PORT`, default 8080 |

## Settings

Put them in `.env` next to `compose.yaml` (Docker Compose reads it). Never commit `.env`.

| Variable | Use |
| --- | --- |
| `SUVA_DB_PASSWORD` | Password of the database user `suva`. Set it on a server. |
| `SUVA_PORT` | Port of the app on the host (default 8080). |
| `LLM_NAME`, `LLM_BASE_URL`, `LLM_API_KEY` | Model endpoint for the work that the app starts (summaries on request). |
| `SUVA_LAW_WATCH` | `on` (default): the API refreshes the law watch at start and every 24 hours (new Fedlex versions, business of the Federal Assembly; `suva.lawwatch`). `off` stops it. |

## Law watch

The API refreshes the law watch in a background thread: at start, then every 24 hours. No cron job is necessary.
A failed refresh writes a log entry and waits for the next one. The first refresh builds the history of two years
(about 35 downloads); a later refresh downloads only new versions.

| Task | Command |
| --- | --- |
| Refresh now | `docker compose exec api python -m suva.lawwatch` (locally: `make law-watch`) |
| See the last refreshes | `docker compose exec db psql -U suva -c 'select * from law_checks order by at desc limit 5'` |
| See a failed refresh | `docker compose logs api \| grep -A 20 "law watch refresh failed"` |

## Start on a new host

1. Install Docker with the Compose plugin, and clone the repository.
2. Get the pipeline data into `data/`:
   `curl -L https://github.com/Uthereal-Labs/zurich-suva-precedent/releases/download/data-v1/rulings.tar.gz | tar -xz -C data`
3. Write `.env` (see Settings).
4. `make stack` (or `docker compose up -d --build --wait`): builds the images and starts the services.
5. `make stack-load` (or `docker compose exec api python -m suva.db.load data`): loads the data into the database.
6. Open `http://<host>:8080`. `GET /api/health` answers `{"status": "ok"}` when the API and the database work.

## Update

| Change | Command |
| --- | --- |
| New code | `git pull`, then `make stack` (rebuilds; the migrations run when the API starts). |
| New pipeline data | Replace the files in `data/`, then `make stack-load` (upserts; the experts' decisions stay). |
| Stop | `make stack-down` (the database volume stays). |
| Backup | `docker compose exec db pg_dump -U suva suva > backup.sql` |


## Deploy to the AWS host

The app host is one Graviton EC2 instance (eu-central-1) in its own VPC. Only ports 80 and 443 are open; there is no
SSH (access through SSM). Caddy gets the TLS certificate for the hostname and asks for one shared user (basic auth).

| Part | Where |
| --- | --- |
| Images | ECR `suva-api`, `suva-web`, tagged with the commit |
| Pipeline files | S3 `suva-app-<account>/data` |
| Settings | SSM Parameter Store `/suva-app/*`: `LLM_*`, `SUVA_DB_PASSWORD`, `SUVA_SITE`, `SUVA_AUTH_USER`, `SUVA_AUTH_HASH` (bcrypt). The plain password of the shared user is in `/suva-app-admin/SUVA_AUTH_PASSWORD`, which the host cannot read. |
| Host files | `/opt/suva`: `compose.yaml`, `compose.prod.yaml`, `.env` (written from the parameters at each deploy), `data/` |

Deploy from a developer machine, with AWS credentials of the account and Docker:

| Command | Effect |
| --- | --- |
| `AWS_PROFILE=<profile> make deploy` | Builds the images of the checked-out commit (arm64), pushes them, and restarts the services on the host. The migrations run when the API starts. |
| `AWS_PROFILE=<profile> make deploy-data` | Copies the pipeline files of `data/` (also the case-law graph that the assistant reads and the bger.ch daily lists) to S3 and the host, and loads them (the experts' decisions stay). |

To change a setting, put the new value into Parameter Store and run `make deploy`. To change the shared password:
`caddy hash-password` gives the hash for `SUVA_AUTH_HASH`.

`provision.sh` created the AWS resources once (`SUVA_HOST`, `SUVA_ZONE`). It also writes a CAA record that allows
Let's Encrypt for the hostname only.

## The host in CDK

`infra/app/cdk` defines the same host as code (VPC, security group, role, instance, Elastic IP, A and CAA records).
The registry and the data bucket stay shared, so a new host replaces the old one without moving images or files.

| Step | Command |
| --- | --- |
| Install | `cd infra/app/cdk && npm ci` |
| Check | `npm run typecheck`, then `AWS_PROFILE=<profile> npx cdk diff -c host=<hostname> -c zone=<zone> -c name=<tag>` |
| Create a host beside the old one | `npx cdk deploy -c host=next.<zone> -c zone=<zone> -c name=suva-app-next` |
| Start the app on it | `SUVA_HOST_TAG=suva-app-next make deploy`, then `make deploy-data` |
| Move the decisions | `pg_dump` on the old host, `psql` on the new one (through S3 and SSM) |
| Switch | Delete the old A and CAA records, deploy the stack with the real hostname, then stop the old host |

`cdk.context.json` stays out of git: the lookups hold the account ID.
