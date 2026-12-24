# Setup

You need Git, Node.js 22 and Google Chrome. The data tools also need Python 3.11 or later.

## Run the site

```sh
git clone https://github.com/armankazmi/india-over-time.git
cd india-over-time
npm --prefix frontend ci
npm --prefix frontend run dev
```

Open <http://localhost:5173>. The page updates as you save. You do not need Python or any keys, because the site's data is in the repository.

## Set up the data tools

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
```

On Ubuntu, install `python3-venv` first if the first command fails:

```sh
sudo apt install python3-venv
```

No keys are needed, except an optional one for the household spending survey (see `.env.example`). To refresh series, see [the architecture guide](ARCHITECTURE.md#refresh-a-series).

## Run the checks

Run the frontend checks for any change to the site:

```sh
npm --prefix frontend run lint
npm --prefix frontend run build
npm --prefix frontend test
```

The tests check the headline cards and the page text, then open every page in the menu, every measure and every study chapter of the production build in Chrome. Build before you test.

Run the Python checks for any change to Python code or data:

```sh
.venv/bin/python -m ruff check .
.venv/bin/python -m unittest discover -s tests
```

GitHub runs the same checks on every pull request.

## Common problems

| Problem | Fix |
| --- | --- |
| `Port 4173 is already in use` | Stop the other preview server, then run the tests again |
| `Chromium distribution 'chrome' is not found` | Install Google Chrome |
| `too many 429 error responses` | The publisher is limiting requests. Wait a few minutes, then run the update again |
| Tests show an old version of the page | Run the build again before the tests |
| A `_vercel/insights` request fails locally | Ignore it. Vercel serves that script only on the live site |
