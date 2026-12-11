# LAN Access (Windows)

The development frontend and backend are configured for same-network access.

- Frontend listens on `0.0.0.0:5173`.
- Backend listens on `0.0.0.0:8000` when started with the documented Uvicorn command.
- Frontend API base uses `window.location.hostname`, so opening the UI at `http://192.168.x.x:5173` makes API requests to `http://192.168.x.x:8000/api/v1`.
- CORS permits localhost and private IPv4 LAN origins (10/8, 172.16/12, 192.168/16).

Use `ipconfig` on the host PC to find its active adapter IPv4 address. Clients must be on the same trusted LAN. If Windows Firewall blocks access, add inbound TCP rules for ports 5173 and 8000 on the Private profile only (commands are in README.md). Do not port-forward these development ports to the internet.
