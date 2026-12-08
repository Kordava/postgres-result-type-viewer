# PostgreSQL Result Type Viewer

A database maintainer can inspect captured synthetic PostgreSQL binary fields. The demo displays the exact value 12345678.901234567890, the array ["x", null, ""], and a timestamp in UTC.

[Run and verify the demo](#run-and-verify-the-demo)

## Run and verify the demo

Verified on Linux with CPython 3.12.3, pip 24.0, and setuptools 80.9.0. The build interpreter needs setuptools 68 or newer.

Start in the checkout root in Bash. Install a wheel into a temporary environment and run the demo from outside the checkout.

```bash
PROJECT="$(pwd)"
RUN_DIR="$(mktemp -d)"
python3.12 -m pip wheel --no-build-isolation --no-deps --wheel-dir "$RUN_DIR" .
python3.12 -m venv "$RUN_DIR/venv"
. "$RUN_DIR/venv/bin/activate"
python -m pip install --no-index --no-deps "$RUN_DIR"/*.whl
cd "$RUN_DIR"
```

```bash
postgres-result-type-viewer "$PROJECT/examples/input.json" > actual.json
diff -u "$PROJECT/examples/expected.json" actual.json
```

## Engineering decision

Converting a binary numeric through floating point loses digits. Decode its base-10000 groups directly to text. Array element lengths distinguish NULL from empty text, and timestamptz is measured from the PostgreSQL UTC epoch.

See the [implementation](src/postgres_result_type_viewer.py) and the [regression tests](tests/test_cli.py).

## Run the tests

Run the full suite from the same temporary directory with its environment active.

```bash
python -m unittest discover -s "$PROJECT/tests" -v
```
