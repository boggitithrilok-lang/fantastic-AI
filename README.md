# Thrilok AI — Online deployment

Thrilok AI is a Flask chat app. This version is prepared for Vercel, uses a hosted PostgreSQL database for chat history, and calls the OpenAI API instead of trying to reach Ollama on your own computer.

## Important before you publish

- The AI provider API may charge for usage. Ask a parent or guardian to create/manage the provider account and billing if the provider requires an adult account. Set a small usage budget/limit before sharing the website.
- Never put API keys or database passwords in `app.py`, JavaScript, screenshots, or GitHub. Add them only as Vercel Environment Variables.
- The app separates chats by a signed browser session. It does not yet have full user accounts or password-based sign-in. A browser's chat history is tied to that browser session.
- Do not enter passwords, payment details, or other sensitive information into a public demo.

## Step 1 — Create the hosted database

1. Create a PostgreSQL project in Supabase.
2. In the Supabase dashboard, open **Connect** and copy a PostgreSQL connection string. For a serverless deployment, use the pooler connection option shown by Supabase.
3. Keep the database password private. If it contains special characters, use the URL-encoded password in the connection string.

The app creates its `chats` and `messages` tables automatically the first time an API route is called. You do not need to run SQL manually.

## Step 2 — Set up the AI provider key

1. Have a parent or guardian handle the AI provider account and any billing or age requirements.
2. Create an API key in that provider account.
3. Keep the key private. Do not paste it into this README or commit it to GitHub.

This project uses the OpenAI API by default. The default model is `gpt-4o-mini`; you can change it with the `OPENAI_MODEL` environment variable if your provider account supports another model.

## Step 3 — Put this updated project on GitHub

1. Download/extract the updated project folder.
2. Replace the old project files in your GitHub repository with all files from this folder.
3. Make sure `app.py`, `database.py`, `requirements.txt`, `vercel.json`, `templates/`, and `public/` are at the repository root. Do not put the project inside an extra nested folder.
4. Commit and push the changes.

## Step 4 — Add environment variables in Vercel

In Vercel, open your project → **Settings** → **Environment Variables**. Add these variables for Production (and Preview if you want preview deployments to work):

| Name | Value |
|---|---|
| `DATABASE_URL` | The PostgreSQL connection string copied from Supabase |
| `OPENAI_API_KEY` | The private API key managed by your parent/guardian |
| `SECRET_KEY` | A long random secret used to sign browser sessions |
| `OPENAI_MODEL` | Optional; defaults to `gpt-4o-mini` |

Generate a secret locally in PowerShell with:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copy the generated value directly into Vercel's `SECRET_KEY` field. Do not share it.

## Step 5 — Redeploy

After saving the environment variables, open **Deployments** in Vercel and redeploy the latest deployment. Environment variable changes do not update an already-running deployment until it is redeployed.

## Step 6 — Test the website

1. Open your Vercel website URL.
2. Confirm the Thrilok AI home page loads.
3. Send a simple test message.
4. Refresh the page and confirm the chat history is still available in the same browser.
5. Open the website in a separate private/incognito window; it should have a separate browser session and separate chat list.

You can also open `/health` on your website. It should return a small JSON response showing `ok: true`.

## Local development

The online version expects the same hosted PostgreSQL database and environment variables when run locally. Create a `.env` file only on your own computer (it is ignored by Git) or set the variables in your terminal. Never commit `.env`.

Install packages and run Flask:

```powershell
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
py app.py
```

Then open `http://127.0.0.1:5000`.

## Troubleshooting

- **Database not ready:** check `DATABASE_URL`, the Supabase connection string, password encoding, and whether the database project is active.
- **AI service is not configured:** add `OPENAI_API_KEY` in Vercel Environment Variables, then redeploy.
- **Invalid AI service key:** replace the key with a valid one in Vercel, then redeploy.
- **Usage limit reached:** ask the account owner to review the provider's usage and billing limits.
- **Page does not update:** confirm the latest GitHub commit triggered a successful Vercel deployment.
