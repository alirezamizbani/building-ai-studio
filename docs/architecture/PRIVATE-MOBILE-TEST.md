# Private mobile test (GitHub Codespaces)

Choose this branch in github.com/codespaces/new, select a 2-core machine, create a codespace. Keep port 8765 **Private** in the Ports panel. Do not make this port Public or Org: GitHub's authenticated private forwarding is the access boundary. The application does not implement independent cloud user authentication. Start the service in the terminal:
```bash
python -m uv run --locked --extra plan python -m gateway.dxf_web_app --plan-studio --port 8765 --codespaces
```
Open the printed HTTPS URL with /plan/ in Safari, authenticated to the owning GitHub account. Normal local mode unchanged. Host and Origin remain exact, CSRF required, loopback bind unchanged. Forwarding itself has not been exercised by CI; tests simulate exact request headers. Stop codespace when not in use and check billing limits. Cloud processing of files is not local storage on H; use non-sensitive test drawings first. No desktop AutoCAD or Ollama on the original PC is connected. Current plan engine and DXF coverage remain bounded; latest product/browser acceptance on base not fully green. No paid API, new lockfile, public deployment or main merge.
