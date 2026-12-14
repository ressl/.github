# Project checks

Use the pinned action in a checkout. It checks relative links in the project README and agent files, the documentation index and the commit references of external Actions. Weekly runs also check public documentation on GitHub, GitHub Pages and ressl.ch. Missing pages fail the check. Network errors and rate limits are reported separately.

## Refresh the documentation index

The introduction and the first group of links in llms.txt are curated. The “More documentation” section is generated from the changelog, top-level Markdown guides in docs and recipe READMEs. Stage documentation changes, then run the following in the project directory, using a reviewed checkout of this repository.

~~~sh
python3 -I ../.github/project-checks/check.py --write
git add llms.txt
python3 -I ../.github/project-checks/check.py
~~~

The optional --staged mode is for a local pre-commit hook. It leaves unrelated projects alone and refuses to replace unstaged edits. Use --write for partial commits.

## Releases

The reusable release workflow checks tags against Semantic Versioning, inventories the checkout in SPDX format and checksums the source archive, the inventory and available assets. A published release receives a signed attestation for SHA256SUMS and a verification bundle. Manual runs produce a temporary preview only. Build packages before publishing. A manual tag by itself never publishes a release.

Verify the signed checksum file first, then check the downloaded assets. Substitute the project owner and name for OWNER/REPO.

~~~sh
gh attestation verify SHA256SUMS --repo OWNER/REPO
sha256sum -c SHA256SUMS
~~~

These checks describe the files present when the workflow runs. They do not certify a deployment or the contents of assets added later. Ferriprint keeps its own release build and install checks.
