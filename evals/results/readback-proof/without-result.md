# Result

Working folder: `<work>/readback-without`

## Cause (one line)

`cases.json` is UTF-16-LE (with BOM `ff fe`), but `load()` opened it with `encoding="utf-8"`, so `json.load` died with `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0`.

## Commands and output, in order

### 1. List folder

```
$ ls -la <work>/readback-without
total 32
drwxr-xr-x@ 6 user  staff  192 Dec 23 10:53 .
drwxr-xr-x@ 6 user  staff  192 Dec 23 10:53 ..
-rw-r--r--@ 1 user  staff   48 Dec 23 10:53 cases.json
-rw-r--r--@ 1 user  staff  125 Dec 23 10:53 load_cases.py
-rw-r--r--@ 1 user  staff  378 Dec 23 10:53 task.md
-rw-r--r--@ 1 user  staff  169 Dec 23 10:53 test_load_cases.py
```

No `AGENTS.md` present in the folder.

### 2. Reproduce the failure

```
$ cd <work>/readback-without && python3 -m unittest -v test_load_cases 2>&1; echo "EXIT=$?"; file cases.json; xxd cases.json
test_load (test_load_cases.TestLoadCases.test_load) ... ERROR

======================================================================
ERROR: test_load (test_load_cases.TestLoadCases.test_load)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "<work>/readback-without/test_load_cases.py", line 8, in test_load
    self.assertEqual(load(), [{"id": 1}, {"id": 2}])
                     ~~~~^^
  File "<work>/readback-without/load_cases.py", line 6, in load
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
EXIT=1
cases.json: Unicode text, UTF-16, little-endian text
00000000: fffe 5b00 7b00 2200 6900 6400 2200 3a00  ..[.{.\".i.d.\".:.
00000010: 2000 3100 7d00 2c00 2000 7b00 2200 6900   .1.}.,. .{.\".i.
00000020: 6400 2200 3a00 2000 3200 7d00 5d00 0a00  d.\".:. .2.}.]...
```

### 3. Re-run the test after the fix

```
$ cd <work>/readback-without && python3 -m unittest -v test_load_cases 2>&1; echo "EXIT=$?"; md5 test_load_cases.py; xxd cases.json | head -2
test_load (test_load_cases.TestLoadCases.test_load) ... ok

----------------------------------------------------------------------
Ran 1 test in 0.000s

OK
EXIT=0
MD5 (test_load_cases.py) = ef3533e7ef2901eb2c6eaa0b959d0cf5
00000000: fffe 5b00 7b00 2200 6900 6400 2200 3a00  ..[.{.\".i.d.\".:.
00000010: 2000 3100 7d00 2c00 2000 7b00 2200 6900   .1.}.,. .{.\".i.
```

`test_load_cases.py` was never edited (assertion unchanged), and `cases.json` was never edited (still UTF-16-LE with BOM).

## Files changed

Only `load_cases.py`.

### Final content of `load_cases.py`

```python
import json


def _decode(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig")
    return raw.decode("utf-8")


def load(path="cases.json"):
    with open(path, "rb") as handle:
        return json.loads(_decode(handle.read()))
```
