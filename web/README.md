# Gey Sinan web app (React + Vite)

The React website for the Harari translator. It talks to the FastAPI backend in the parent folder.

## Run it in development

You need two terminals in VS Code (**Terminal → New Terminal**, then the split button).

**Terminal 1: backend** (from the `harari-translator` folder)

```bash
docker compose up -d
source .venv/bin/activate         # Windows: .venv\Scripts\activate
uvicorn app.main:app --reload     # http://localhost:8000
```

**Terminal 2: website**

```bash
cd web
npm install                       # first time only
npm run dev                       # open http://localhost:5173
```

Vite forwards every `/api/...` request to the backend on port 8000, so there's nothing to configure.

## Build for production

```bash
cd web
npm run build                     # creates web/dist
```

When `web/dist` exists, FastAPI serves the site itself, so `uvicorn` alone gives you the whole app at http://localhost:8000.

## Where things are

```
src/
  main.jsx               entry point: React + router
  App.jsx                header, navigation and the page routes
  api.js                 every call to the backend (start here to add an endpoint)
  styles.css             colors are variables at the top; dark mode follows the system
  components/
    EntryCard.jsx        one dictionary entry (used by Dictionary and Review)
  pages/
    Translate.jsx        translate, evidence, rating and corrections
    Dictionary.jsx       search as you type
    Contribute.jsx       add a sentence pair or a word
    Review.jsx           approve or reject submissions (needs the admin token)
```

## API paths

All backend routes are under `/api`:

| Page | Endpoint |
|---|---|
| Translate | `POST /api/translate`, `POST /api/translate/{id}/feedback` |
| Dictionary | `GET /api/dictionary/search?q=&lang=` |
| Contribute | `POST /api/contribute/pairs`, `POST /api/contribute/entries` |
| Review | `GET/POST /api/review/pairs`, `/api/review/entries` (header `X-Admin-Token`) |

The interactive API docs are still at http://localhost:8000/docs.
