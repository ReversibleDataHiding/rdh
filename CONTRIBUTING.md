# Contributing to rdh

An independent reproduction is as useful as a new implementation. You can start
by checking one published number, improving a worked example or reporting an
image that fails to round-trip.

- [Report a bug](https://github.com/ReversibleDataHiding/rdh/issues/new?template=bug.yml)
- [Share a reproduction](https://github.com/ReversibleDataHiding/rdh/issues/new?template=reproduction.yml)
- [Propose an algorithm](https://github.com/ReversibleDataHiding/rdh/issues/new?template=algorithm.yml)

For a security concern use the [private reporting channel](SECURITY.md).
Please follow the [code of conduct](CODE_OF_CONDUCT.md).

## Local checks

From a checkout with Python 3.10 or later and an active virtual environment, run

```sh
python -m pip install -e ".[dev,docs]"
python -m pytest -q
ruff check .
ruff format --check .
python -m mkdocs build --strict
```

Run only the relevant checks while developing. Before submitting a change,
describe what you tested and flag any checks you could not run. For a docs-only
change, build the site and check the rendered page.

## Reproduce a result

Follow the [benchmark procedure](https://reversibledatahiding.com/algorithms/benchmarks/).
Give the paper's DOI, table or figure, the input checksum and preparation, payload
in bits, algorithm settings and software versions. Include the command, measured
result and any differences. Share a generated example or a link to the original
dataset when redistribution rights are unclear. Keep personal images and private
messages out of reports.

## Implement a method

Discuss the paper and scope in an issue before investing in a large port. State
what information the recipient needs. Keep the marked image self-contained and
account for headers, location maps and every saved bit in capacity.

1. Implement the hooks on `rdh.ReversibleMethod` described in the
   [API reference](https://reversibledatahiding.com/api/).
2. Use `rdh.testing.check_method` on small, saturated, smooth and textured arrays.
   Check both payload and original pixels, no input mutation, full capacity,
   empty data, and one byte too many. Explain zero-capacity behaviour.
3. Add a paper reference, a worked example and any deviations from the paper.
   Include measurements at matched payloads using a reproducible command.
4. Open a focused pull request referencing the issue. Include the source and
   license of any code or data you introduce. Contributions use Apache-2.0.

The [roadmap](ROADMAP.md) lists current research questions.
