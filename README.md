## One time cert 
```
docker compose run --rm certbot certonly \
  --webroot -w /var/www/certbot \
  --email you@example.com --agree-tos --no-eff-email \
  -d photos.davidhappel.nl
```