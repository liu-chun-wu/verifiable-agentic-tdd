---
name: tdd-workflow
description: Use this skill when implementing an approved NoteGenius specification, fixing a confirmed bug, or refactoring backend code. Enforces test-driven development with recorded RED, GREEN, refactor, and regression evidence for Django/DRF using pytest.
license: MIT
---

<!--
Adapted from ECC (https://github.com/affaan-m/ECC) .agents/skills/tdd-workflow/SKILL.md
at revision 3f14a103a8694e51c1df9a806217a6d0b5f7a6f7. MIT License; see .claude/ECC-LICENSE.
Adaptations are recorded in the final-project repository (doc/ecc-component-analysis.md).
-->

# Test-Driven Development Workflow (NoteGenius backend)

This skill ensures that every behavior change follows TDD principles and leaves recorded evidence that the test failed before the implementation existed.

## When to Activate

- Implementing an approved specification
- Fixing a confirmed bug
- Refactoring existing backend code
- Changing an API endpoint, serializer, view, or permission

## Core Principles

### 1. No Implementation Without an Observed Failure
Write a test for EVERY requirement in the specification and record each test run BEFORE the first implementation change. Implement only for requirements whose test was observed failing for the right reason.

A new test that passes before any implementation stops that requirement's cycle. Either the behavior is already complete (record the test as characterization) or the test is inadequate (revise it and record a new RED run). In neither case is there anything to fix, so do not change implementation code for it.

### 2. Evidence Requirements
- Run every RED, GREEN, refactor, and regression command through `tools/record_command.py` (see the command sheet in `.agent-input/`).
- Record each requirement's cycle in the cycle log described in the command sheet.
- Keep every attempt, including failed or invalid ones. Never delete or rewrite earlier records.
- Coverage is measured and reported. The project's coverage threshold is decided by the human; do not invent a percentage gate.

### 3. Scope
- Cover every requirement, partition, and boundary stated in the specification.
- Test error scenarios and persisted state, not only response codes.
- Implement only what the specification requires.

### 4. Test Levels

#### Unit tests
- Pure helpers, serializer validation logic

#### Integration tests (primary level for this project)
- API endpoints through DRF `APIClient`
- Real database operations on the isolated SQLite test database
- Real authorization and session handling

External services (the Gemini provider) are the only boundary to substitute. A test that reaches `app01.utils.call_gemini` fails automatically.

## TDD Workflow Steps

### Step 0: Use the Project Test Runner

The runner is pytest with pytest-django, configured in `backend/pytest.ini` (`DJANGO_SETTINGS_MODULE = Test.settings_test`). Run all commands from `backend/`. Use exactly the commands in the command sheet; they match the session's permission rules.

### Step 1: Map the Specification to Behaviors
List each requirement ID from the specification, the observable outcome it requires (status code, response field, database state), and every partition or definition the specification states (for example, how equality is defined).

### Step 2: Write the Tests for All Requirements
Before any implementation change, write tests covering every requirement and every stated partition. Place tests in the directory named by the command sheet. Example structure:

```python
import pytest
from rest_framework.test import APIClient

from app01.models import Note, User


@pytest.fixture
def owner(db):
    return User.objects.create(username="owner", email="owner@example.test", password="secret123")


@pytest.fixture
def owner_client(owner):
    client = APIClient()
    session = client.session
    session["user_id"] = owner.pk  # application session identity
    session.save()
    return client


@pytest.mark.django_db
def test_rejects_invalid_input_without_creating_note(owner, owner_client):
    before = Note.objects.count()

    response = owner_client.post("/api/notes/", {...}, format="json")

    assert response.status_code == 400
    assert "field_name" in response.json()
    assert Note.objects.count() == before
```

Supply all unrelated required fields, so the behavior under test is the only reason for failure.

### Step 3: Run Every Test and Record RED (Gate)
Run each new test through the recorder, still before any implementation change. Inspect each `output.log`:
- A failed assertion or an application error that shows the missing behavior is a valid RED.
- Syntax errors, import errors, missing packages, database setup failures, and wrong test paths are invalid RED. Fix the setup and record a new RED under a new name.
- If a test passes, STOP that requirement's cycle and decide: is the behavior already complete? Record the test as `characterization`. Is the test inadequate (wrong input, weak oracle, unrelated required field missing)? Revise it and record a new RED. Never change implementation code to make a test fail.

Do not start Step 4 until every requirement has a recorded classification. Requirements whose tests are all characterization need no implementation.

### Step 4: Implement the Minimum Code
Write the smallest change that satisfies the recorded failing tests. Change only code required by those tests.

### Step 5: Run the Tests Again and Record GREEN
Run each previously failing test ID through the recorder under a new record name.

### Step 6: Refactor
Improve code quality while keeping tests green:
- Remove duplication
- Improve naming
- Improve readability

Record the test run after refactoring, or record why refactoring was skipped.

### Step 7: Run the Regression Suite
Run the full suite through the recorder. All previously passing tests must still pass.

### Tests Added After Implementation Starts
Avoid them: Step 2 should be complete. If you discover a missing case after Step 4 begins, write the test, run it through the recorder, and log it as `post-implementation` with the reason. Such a test has no observed RED and does not count as test-first evidence. Report every such test.

Finish by measuring coverage with the command in the command sheet and reporting the result.

## Common Testing Mistakes to Avoid

### WRONG: Testing implementation details
```python
# Don't assert on internal helper calls
assert serializer._validated_tags == [...]
```

### CORRECT: Test observable behavior
```python
# Assert the HTTP outcome and the persisted state
assert response.status_code == 400
assert Note.objects.filter(title="t").count() == 0
```

### WRONG: Passing for the wrong reason
```python
# Missing required fields make this fail regardless of the rule under test
response = client.post("/api/notes/", {"title": "x" * 201}, format="json")
assert response.status_code == 400
```

### CORRECT: Isolate the rule under test
```python
payload = {"user": owner.pk, "title": "x" * 201, "content": "c", "tag_names": []}
response = client.post("/api/notes/", payload, format="json")
assert response.status_code == 400
assert "title" in response.json()
```

### WRONG: Tests that depend on each other
Each test creates its own users and notes with explicit, unique names. Seed-migration data exists in the database; assert changes relative to the state your test creates.

## Best Practices

1. **Write Tests First** - Always TDD
2. **One Behavior Per Test** - Focus on a single requirement
3. **Descriptive Test Names** - Name the requirement and outcome
4. **Arrange-Act-Assert** - Clear test structure
5. **Substitute Only External Boundaries** - Keep ORM, serializers, and permissions real
6. **Test Boundaries** - Smallest invalid, largest valid, empty, and repeated inputs as the specification defines them
7. **Test Error Paths** - Assert the error and the unchanged state
8. **Keep Tests Fast** - The isolated SQLite database is in memory
9. **Clean Up After Tests** - pytest-django rolls back each test
10. **Report Honestly** - Unknown or invalid RED observations are reported as such

## Success Criteria

- Every specification requirement has a test with a checked oracle
- Every implemented requirement has a RED recorded before the first implementation change, then GREEN and regression evidence
- Every test that passed before implementation is classified as characterization or revised; none drove an implementation change
- All tests pass at the end; none are skipped or disabled
- Coverage is measured and reported for the human's decision
- The cycle log and final report list limitations and open questions

---

**Remember**: the recorded RED is the proof that the test came first. If nothing failed, there is nothing to fix.
