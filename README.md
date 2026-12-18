# TicketHound<sup>™</sup>
***Track down the best prices for NBA Games.***

This project uses a Next.js Frontend, FastAPI Backend, and PostgreSQL DB.

*PostgreSQL DB - Docker SetUp Instructions:*
docker compose up -d
docker compose ps
docker compose exec db psql -U tickethound -d tickethound
\dt