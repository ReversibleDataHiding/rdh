# About

`rdh` is written by Shaik Ahmad, whose PhD research at Vellore Institute of Technology was on
reversible data hiding in images. It is free software under the
[Apache 2.0 license](https://github.com/ReversibleDataHiding/rdh/blob/main/LICENSE).

## Why this project exists

When two experiments disagree, the difference may come from pixel pairing,
image conversion or even how overhead is counted. This project makes those
choices visible. The [pairing experiment](algorithms/benchmarks.md#difference-expansion-and-pairing-direction)
shows how changing one setting affects the comparison with a published result.

Students can trace a method from the [paper](research.md) to its implementation.
Researchers can run a new method on the same pixels and payloads and check
whether every bit comes back. [Contribute a result or correction](contribute.md).

## How to cite

If you use the library in your work, please cite it and state the version. The repository
includes a
[citation file](https://github.com/ReversibleDataHiding/rdh/blob/main/CITATION.cff), and GitHub
turns it into BibTeX under *Cite this repository*. Please also cite the paper of each method you
use. The [algorithm pages](algorithms/index.md) list them.

## Get in touch

Questions, bug reports and corrections are welcome as
[GitHub issues](https://github.com/ReversibleDataHiding/rdh/issues).
