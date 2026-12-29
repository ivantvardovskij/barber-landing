# Barbershop landing page with booking requests by email

A one-page site for a small business. A client picks a service, barber, day and time, and the owner gets the request by email, in Telegram or both. Demo project: Sharp Cut is not a real barbershop.

- English and Ukrainian
- Works on phones and computers
- No frameworks: HTML, CSS, JavaScript and one Python function
- API keys and tokens stay on the server
- Input checks, a spam trap and a basic request limit

## Run locally

    python dev.py

Open http://localhost:8765. Without keys the form runs in demo mode and sends nothing.

## Connect email

1. Create an account at resend.com and an API key with sending access.
2. Copy `.env.example` to `.env` and fill in `RESEND_API_KEY` and `LEAD_EMAIL`.
3. Without your own domain, Resend delivers only to the address of your Resend account. To send to any address, verify a domain there and set `MAIL_FROM`.

## Connect Telegram (optional)

1. Create a bot with @BotFather and send it any message.
2. Find your chat id, for example with @userinfobot.
3. Copy `.env.example` to `.env` and fill in `BOT_TOKEN` and `CHAT_ID`.

## Deploy to Vercel

Import the repository (no build step is needed) and add the same environment variables.

## Tests

    python -m unittest discover tests

## Change the content

The interior and portraits are SVG drawings in `public/index.html`, so there are no stock photos to license. Texts are in `public/index.html` (English) and `public/app.js` (Ukrainian). Services, prices and barbers are in `public/app.js` and `api/lead.py`: keep both in step.
