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

### Verify a release

Download all files listed in `SHA256SUMS` to an empty directory. Verify the checksum file before you use it. For the shared workflow the source is the project repository and the signer is in `ressl/.github`. Supply both identities and the expected tag.

This example uses the [Mahlkönig E64 WS 1.2.7 release](https://github.com/ressl/mahlkoenig-e64-ws/releases/tag/v1.2.7). Change the first two values for another project using the shared workflow.

```sh
project=ressl/mahlkoenig-e64-ws
tag=v1.2.7
gh release download "$tag" --repo "$project" &&
gh attestation verify SHA256SUMS --repo "$project" \
  --signer-workflow ressl/.github/.github/workflows/release-evidence.yml \
  --source-ref "refs/tags/$tag" &&
sha256sum -c SHA256SUMS
```

To check the downloaded attestation bundle, add `--bundle provenance.jsonl` to the verification command. For stricter checks, supply `--source-digest` with the expected source commit and `--signer-digest` with the workflow commit pinned in the project’s `.github/workflows/evidence.yml`. Use values from a trusted checkout. On macOS, `shasum -a 256 -c SHA256SUMS` can check the files.

Ferriprint signs inside its own versioned Linux workflow. Verify its future signed releases with `--repo ressl/ferriprint` and `--signer-workflow ressl/ferriprint/.github/workflows/release.yml`. Run these checks only for releases that provide signed checksums.

These checks describe the files present when the workflow runs. They do not certify a deployment or the contents of assets added later. Ferriprint keeps its own release build and install checks.
