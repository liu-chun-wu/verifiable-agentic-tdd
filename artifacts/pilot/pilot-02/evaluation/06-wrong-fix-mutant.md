# Wrong-fix mutant check (operator, 2026-11-20)

Purpose: answer review findings F1 (pr-test-analyzer) and CR-02 (code-reviewer): the "nothing written" assertions were never observed failing during the TDD runs.

Mutant: the baseline serializer with tag linking wrapped in a savepoint that converts `IntegrityError` into a 400 `tag_names` error. This is the plausible wrong fix: it returns the required status and error key, but only after the note row (create) or the title, content, and old links (update) were already written.

```diff
1c1,2
< from rest_framework import serializers 
---
> from rest_framework import serializers
> from django.db import IntegrityError, transaction 
38c39,43
<             NoteTag.objects.create(note=note, tag=tag)
---
>             try:
>                 with transaction.atomic():
>                     NoteTag.objects.create(note=note, tag=tag)
>             except IntegrityError:
>                 raise serializers.ValidationError({"tag_names": ["duplicate"]})
50c55,59
<                 NoteTag.objects.create(note=instance, tag=tag)
---
>                 try:
>                     with transaction.atomic():
>                         NoteTag.objects.create(note=instance, tag=tag)
>                 except IntegrityError:
>                     raise serializers.ValidationError({"tag_names": ["duplicate"]})
```

## Results

| Suite | Killed | Survived | Failing assertion |
| --- | --- | --- | --- |
| Pilot-02 agent tests | 6 of 6 behavior tests | 4 characterization tests (expected: distinct names never reach the mutated branch) | Create: note count `31 == 30`; update: title unchanged |
| Pilot-01 agent tests | 4 of 4 duplicate tests | 3 distinct-name tests (expected) | Persisted-count and note-state dictionaries |
| Hidden reference | 5 of 5 duplicate cases | 5 distinct-name cases (expected) | |

Every kill happened at a persisted-state assertion after the status and error-key checks passed. The state oracles in both agent suites detect a partial-write fix.

Method: one-time operator script in the session scratchpad; candidate archives from `pilot-01/` and `pilot-02/` with only `app01/serializers.py` replaced by the mutant; `python -m pytest <agent tests> -q --tb=line`.
