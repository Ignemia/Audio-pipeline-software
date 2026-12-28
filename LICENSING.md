# Licensing

Simply Voice is Copyright (C) 2026 Ignemia. There are two versions, and they are licensed differently.

| | Python version (this repository) | Rust version (planned) |
|---|---|---|
| Purpose | Experimental version, where new ideas are tried first; it keeps getting updates | The finished application |
| Price | Free | One purchase per major version |
| Source code | Open, AGPL-3.0-or-later | Not published |
| Copy protection | None | None |

## The Python version

It is completely free and open-source software under the **GNU Affero General Public License, version 3 or later**.
The full text is in [LICENSE](./LICENSE). In short (the licence text decides):

- You may use it for anything, including paid work such as streaming, recording or calls.
- You may read, change and share it.
- If you give a copy to others, or let others use a changed version over a network, you must offer them the complete
  source under the same licence.
- There is no warranty.

## The Rust version

The Rust rewrite does not exist yet. This is the plan for it; the terms that apply will come with each release.

- You buy it once per major version (1.x, 2.x, ...).
- Every update within that major version is included: small new features, bug fixes, hotfixes and security fixes.
- A copy never moves to the next major version by itself: `v1.2.0 -> v1.3.1` is an included update, `v1.x.y -> v2.w.z`
  is a new purchase. The version you bought keeps working.
- Its source code will not be published.
- It will have no DRM, and I will not go after people who share or redistribute it. I want everyone to have access to
  this software.
- Why it has a price at all: if I ask you to support me with money, you should get something back, and the finished
  Rust application is the best thing I can offer.

## Training data and voice samples

- The recordings used to train the project's own models are not provided, for any purpose. They are not part of this
  repository or of the source code offered under the AGPL.
- Nobody is expected to provide training data. **Please do not send voice recordings.** Submissions may open later,
  once safe storage of the samples and quality checks are worked out.

## Additional permission (GNU AGPL version 3, section 7)

If you modify this Program, or any covered work, by linking or combining it with NVIDIA CUDA libraries, or with the
Microsoft DirectML or Windows Machine Learning runtime libraries (or modified versions of those libraries),
containing parts covered by the terms of their own licences, the licensors of this Program grant you additional
permission to convey the resulting work.

## Earlier versions

Versions published before 2026-12-24 declared "Apache-2.0 OR MIT". Those copies stay under those terms.

## Third-party parts

Downloaded models, libraries and optional downloads keep their own licences:
[THIRD_PARTY_NOTICES.md](./THIRD_PARTY_NOTICES.md).
