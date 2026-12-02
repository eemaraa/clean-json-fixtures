# Clean JSON Fixtures

Turn a JSON sample into a smaller, repeatable test fixture without sending it to a service.

Python 3.10 or later; no dependencies. Generate a local key once and keep it private. Use the same key to produce the same substitute values across runs.

    python -c "from pathlib import Path; import secrets; Path('fixture.key').open('xb').write(secrets.token_bytes(32))"
    python clean_json_fixtures.py input.json schema.json --key-file fixture.key --output fixture.json

For an object containing a users list, a sample schema is:

    {"users": [{"name": "name", "email": "email", "account_id": "id", "quantity": "keep"}]}

Omitted fields are dropped at every level. A one-item schema array applies its rule to every element. Use name, email, or id for deterministic stand-ins; redact to replace a whole value; keep to copy a scalar unchanged. Missing input fields are omitted. ID masks are strings, and the tool never overwrites the input or an existing output.

This is a fixture helper, not a guarantee of anonymization. Keep copies the original value, and lengths, counts, and associations can still disclose information. Don't include private field names in the schema, don't commit the input or key, and review the generated fixture before sharing. Masked email values use the reserved example.invalid domain.

Exit codes: 0 on success, 2 on invalid input or an existing output. Run tests with python -m unittest discover -s tests -v.
