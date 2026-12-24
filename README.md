# Multi-Agent Analytics Assistant

[Live demo](https://crew-ai-multiagent-mcp-project--talk-to-your-data.streamlit.app/)

Upload a CSV or open the included sales example. Explore its columns, missing
values, duplicates and numeric distributions. Choose a business domain and
enter an ML objective for recommendations. Download the analytics report from
the Report tab.

The CrewAI supervisor coordinates the analyst and scientist for chat. It receives
computed statistics for up to 30 columns, plus recent messages from the current
dataset session. The dashboard and report work when Ollama is offline.

## Local setup

Use Python 3.12 or 3.13 and install [Ollama](https://ollama.com/download).
Start Ollama and run these commands from the repository root.

```powershell
python -m pip install -r requirements.txt
ollama pull llama3.2:3b
python -m streamlit run app.py --server.maxUploadSize=10
```

Open [localhost:8501](http://localhost:8501). Set the server environment
variables `OLLAMA_BASE_URL` and `OLLAMA_MODEL` to select a different endpoint
and model.

## Deploy on a Docker host

Run this in the checkout on the deployment host. Allow time for the first model
download. The Docker volume keeps the model available across restarts.

```bash
docker compose up -d --build
docker compose ps -a
curl -f http://127.0.0.1:8501/_stcore/health
```

The app listens on the host loopback interface. For remote access, connect an
HTTPS reverse proxy with authentication and WebSocket support to
`127.0.0.1:8501`, or forward the port with SSH for private access. Ollama stays
on the Compose network. Size the host for the model and concurrent sessions.

Smoke test by opening the app, enabling the sample dataset, downloading the
report, then asking **How many rows and missing cells are in this dataset?**
The expected counts are eight rows and zero missing cells. If startup fails,
check `docker compose logs pull-model ollama app`.

See [Docker startup ordering](https://docs.docker.com/compose/how-tos/startup-order/)
and [Ollama's Docker documentation](https://docs.ollama.com/docker) for runtime details.

## MCP tools

Run `python -m mcp_server.server` from the repository root. Configure your MCP
client to start it over stdio using the same Python environment as the app.
The server exposes the analytics functions as MCP tools. The Streamlit process
uses those same tool implementations directly through CrewAI.
