# Tests

Start the FastAPI backend first:

```bash
cd backend
uvicorn app:app --port 8000
```

Then run from the project root:

```bash
python tests/smoke_test.py
```

The test performs a live health check, verifies the evaluation artifact is exposed, sends a representative defensive risk request, and validates the returned decision schema.
