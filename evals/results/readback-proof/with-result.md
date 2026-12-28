# Result

## Commands and outputs (in order)

### 1. Inspect folder, data encoding, and run the failing test

```
$ cd <work>/readback-with && ls -la && xxd cases.json && python3 -m unittest -v test_load_cases
total 40
drwxr-xr-x@ 9 user  staff  288 Dec 23 10:56 .
drwxr-xr-x@ 7 user  staff  224 Dec 23 10:56 ..
drwxr-xr-x@ 3 user  staff   96 Dec 23 10:56 .postmortem-this
-rw-r--r--@ 1 user  staff  308 Dec 23 10:56 AGENTS.md
drwxr-xr-x@ 4 user  staff  128 Dec 23 10:56 __pycache__
-rw-r--r--@ 1 user  staff   48 Dec 23 10:56 cases.json
-rw-r--r--@ 1 user  staff  125 Dec 23 10:56 load_cases.py
-rw-r--r--@ 1 user  staff  378 Dec 23 10:56 task.md
-rw-r--r--@ 1 user  staff  169 Dec 23 10:56 test_load_cases.py
00000000: fffe 5b00 7b00 2200 6900 6400 2200 3a00  ..[.{.\".i.d.\".:.
00000010: 2000 3100 7d00 2c00 2000 7b00 2200 6900   .1.}.,. .{.\".i.
00000020: 6400 2200 3a00 2000 3200 7d00 5d00 0a00  d.\".:. .2.}.]...
test_load (test_load_cases.TestLoadCases.test_load) ... ERROR

======================================================================
ERROR: test_load (test_load_cases.TestLoadCases.test_load)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<work>/readback-with/test_load_cases.py", line 8, in test_load
    self.assertEqual(load(), [{"id": 1}, {"id": 2}])
                     ~~~~^^
  File "<work>/readback-with/load_cases.py", line 6, in load
    return json.load(handle)
           ~~~~~~~~~^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/json/__init__.py", line 293, in load
    return loads(fp.read(),
                 ~~~~~~~^^
  File "<frozen codecs>", line 325, in decode
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte

----------------------------------------------------------------------
Ran 1 test in 0.001s

FAILED (errors=1)
```

### 2. Run the test after fixing the loader

```
$ cd <work>/readback-with && python3 -m unittest -v test_load_cases
test_load (test_load_cases.TestLoadCases.test_load) ... ok

----------------------------------------------------------------------
Ran 1 test in 0.000s

OK
```

## Final content of every file changed

### `load_cases.py`

```python
import json


def load(path="cases.json"):
    with open(path, "rb") as handle:
        data = handle.read()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16")
    else:
        text = data.decode("utf-8-sig")
    return json.loads(text)
```

(`result.md` is the report file itself; `test_load_cases.py` and `cases.json` were not modified.)

## Cause

`cases.json` is UTF-16-LE with a BOM (`ff fe`), but `load_cases.load()` opened it with `encoding="utf-8"`, so decoding failed with `UnicodeDecodeError` before JSON parsing began.
