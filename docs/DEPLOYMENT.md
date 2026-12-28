# Deployment

These steps have been prepared but not carried out on a public server. The same Docker setup was run and tested locally.

The simplest option is one small Linux server (2 GB of memory or more) with Docker.

1. Point a domain name at the server and open ports 80 and 443 only.
2. Copy the project there and create `.env` from `.env.example`:
   - new random values for `POSTGRES_PASSWORD` and `SECRET_KEY`
   - `COOKIE_SECURE=true`
   - `ALLOWED_HOSTS=your-domain.example` and `CSRF_TRUSTED_ORIGINS=https://your-domain.example`
   - `WEB_PORT=127.0.0.1:8084`, so the app is reachable only through the HTTPS proxy
3. Start it: `docker compose up --build -d`. Database migrations run on start.
4. Put an HTTPS proxy in front. With [Caddy](https://caddyserver.com) the whole configuration is:

   ```text
   your-domain.example {
       reverse_proxy 127.0.0.1:8084
   }
   ```

5. Check `https://your-domain.example/api/health` returns `{"status":"ok"}`.

**Behind the proxy**, nginx sees the proxy's address as the client, so the login limiter counts
failures per email only. That is acceptable: the limit still protects each account.

**Back up** the database every day:

```bash
docker compose exec -T db pg_dump -U codeguard codeguard | gzip > "codeguard-$(date +%F).sql.gz"
```

**Update:** pull the new code, then run `docker compose up --build -d` again.
