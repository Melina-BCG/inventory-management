# Tests

Tests for the Factory Inventory Management System. There are two suites:

- **Backend:** API tests using pytest and FastAPI's TestClient.
- **Frontend:** checks that use Node's built-in test runner. They test the translation files and the currency formatting, and need no packages installed.

Both run automatically on every pull request and on every push to `main`, through `.github/workflows/tests.yml`.

## Test structure

```
tests/
├── pytest.ini                 # Pytest configuration
├── backend/
│   ├── conftest.py            # Test client and fixtures
│   ├── test_dashboard.py      # Dashboard summary (13 tests)
│   ├── test_inventory.py      # Inventory (10 tests)
│   ├── test_misc_endpoints.py # Demand, backlog, spending, root (17 tests)
│   ├── test_orders.py         # Orders: filters, quarters, lookup by id (25 tests)
│   ├── test_reports.py        # Quarterly and monthly reports with filters (15 tests)
│   ├── test_restocking.py     # Restocking orders (12 tests)
│   └── test_tasks.py          # Profile menu tasks (15 tests)
├── frontend/
│   ├── currency.test.mjs      # USD rounding, JPY conversion (5 tests)
│   └── locales.test.mjs       # en/ja translations in sync, UI keys exist (6 tests)
└── README.md
```

## Running the tests

### Backend
```bash
cd tests
uv run --project ../server pytest
```

Run a single file or test:
```bash
uv run --project ../server pytest backend/test_orders.py
uv run --project ../server pytest backend/test_orders.py::TestOrdersEndpoints::test_get_all_orders
```

Run with a coverage report (pytest-cov is in the server's dev dependencies):
```bash
uv run --project ../server pytest --cov=../server --cov-report=html
```

### Frontend
From the repository root:
```bash
node --test tests/frontend/*.test.mjs
```

List the files with the glob rather than passing the folder: Node 22 doesn't search a folder given as an argument.

Or from `client/`:
```bash
npm test
```

## What the frontend checks catch

- **Translations out of sync:** a key added to `en.js` but not `ja.js`, or the other way round. It also flags a `{placeholder}` that differs between the two languages, or an empty string.
- **A typo in a key, or a missing key:** every `t('...')` call in `App.vue`, `views/` and `components/` must point to a real string in both languages.
- **Keys built from data:** the keys built at runtime, such as `` t(`status.${order.status}`) ``, are checked against the values the data uses.
- **Currency formatting:** USD amounts round rather than cut off decimals, and JPY converts at the fixed rate.

## Adding tests

- **Backend:**
  - Add `tests/backend/test_<feature>.py`.
  - Use the `client` fixture from `conftest.py`, inside a `Test<Feature>Endpoints` class.
  - Follow `.claude/skills/backend-api-test/SKILL.md`.
- **Frontend:**
  - Add `tests/frontend/<name>.test.mjs`, using `node:test` and `node:assert/strict`.
  - Import only plain modules. Anything that imports Vue would need `npm install` first.

## Notes

- **No database:** all backend tests use the in-memory mock data.
- **Tests that change data:** the tasks and restocking endpoints keep their data in memory. Their tests clear it before and after each test, so the tests run independently and in any order.
