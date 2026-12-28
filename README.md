# Macro Preflight

Check a TinyTask+ JSON recording before sharing it or running it again.
The checker reads a local file and prints counts. It never plays the recording,
contacts a server, or prints recorded keys, coordinates, filenames or window data.

## Run

Download [preflight.py](preflight.py) and run with Python 3.9+ on Windows,
macOS or Linux. No packages or desktop permissions are required.

    python preflight.py recording.ttp
    python preflight.py --json recording.ttp

Try it with a synthetic file containing this one-line JSON array:

    [[0,"d",10,10,"left"],[0.5,"m",20,20]]

The report shows one button held at the end. Check whether the recording
was cut short before replaying it.

## Read the result

| Exit | Meaning |
| --- | --- |
| 0 | No keyboard events, window metadata or unbalanced inputs detected |
| 1 | Review required. A key may contain typed text, a window field is present, or a press and release do not match |
| 2 | Invalid, unreadable or unsupported input, or larger than 16 MiB |

Both bare event arrays and objects with an events array are supported.
Timestamps must be nonnegative and nondecreasing. Key repeats count as
one held key until release. Keys are matched by their complete JSON object,
so differing key representations may cause false positives.

This is a structural check, not a guarantee that a file is safe. Pointer
locations, timing, arbitrary metadata and even aggregate reports may reveal
information. The checker does not inspect arbitrary metadata for secrets,
sanitize files, or parse binary .rec files.

## Check staged recordings with pre-commit

If your project already uses pre-commit, copy [preflight.py](preflight.py)
into its root. Copy the local hook from
[.pre-commit-config.yaml](.pre-commit-config.yaml) into the existing
`repos` list, or use the whole file for a new configuration. The hook
uses the `python` on your PATH. Run these commands in the project root:

    pre-commit install
    pre-commit run macro-preflight --all-files

The first command enables checks on future commits. The second checks
tracked recordings, including files already committed. The hook runs
locally on staged .ttp files, checks each file even after a failure and
blocks the commit on exit 1 or 2. Reports use numbers instead of names.
Run the checker on individual files to identify which ones need review.
Leave private recordings out of Git even if the hook passes.

To try the same batch check without pre-commit, use:

    python preflight.py --batch -- first.ttp second.ttp

## Contribute

Run the tests with:

    python -B -m unittest -v

Please reproduce issues with invented events only. Never upload a real
recording or post private input data. Useful test cases include keyboard
layout differences and platform-specific event formats.

MIT licensed. Independent project, developed with AI assistance.
