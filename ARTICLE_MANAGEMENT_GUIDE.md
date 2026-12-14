# Manage portfolio articles with GitHub Actions

The portfolio stores its article catalog in the repository’s root `articles.json`. The homepage displays up to three featured articles, and `articles/` displays the whole catalog. Both fetch the same file. Article text stays on its original publishing platform.

## Publish, edit or delete

Open the repository’s **Actions** tab and select a workflow. Use **Run workflow** and select the default branch, `feature/immersive-3d-portfolio`.

| Workflow | What to enter |
| --- | --- |
| **Publish Article** | Title, public article URL, description, date as YYYY-MM-DD, and platform. Optionally enter a public thumbnail URL, comma-separated tags, category, and featured status. |
| **Edit Article** | Paste the ID or slug from `articles.json`. Fill only the fields you want to edit. Use `!clear` for thumbnail, tags, or category to remove their values. Set Featured to `false` to remove an article from the homepage. |
| **Delete Article** | Paste the exact ID or slug of the article to remove. This deletes its portfolio listing. The original publication remains available at its platform. |

Use **Dry run** to run validation and tests without creating a commit. Dry runs read the branch you selected. Look up the ID or slug in the catalog on that branch for an edit or delete dry run. Publish a LinkedIn article on LinkedIn first, then submit its public URL here. Publishing on LinkedIn itself does not trigger any portfolio update.

The catalog is read newest first. IDs are random and slugs derive from titles, with suffixes for collisions. Both stay stable after a title edit. Tracking query parameters, trailing slashes, fragments, and common host variants are ignored for duplicate detection. Meaningful query parameters are retained. Publish and edit validate URL syntax. The browser handles thumbnails that fail to load.

## Setup and deployment

1. Keep the workflow files on the default branch. GitHub requires the manual workflow to exist there before exposing **Run workflow**.
2. Ensure Actions are enabled. The workflow requests permission to write contents, open pull requests, and dispatch the Pages workflow. It uses the runner’s built-in repository token.
3. The default article target is `feature/immersive-3d-portfolio`. To use a different production branch, update the repository variable `ARTICLE_TARGET_BRANCH`, the branch used by `deploy-github-pages.yml`, and the production branch in Cloudflare Pages together.
4. For a PR-first repository, set the Actions variable `ARTICLE_REQUIRE_PR` to `true`. Enable **Allow GitHub Actions to create and approve pull requests** under **Settings → Actions → General** when this is permitted by the organization. The workflow only creates PRs.
5. Open the GitHub Pages deployment run and Cloudflare Pages deployment history after publishing. Verify both sites from their public URLs. GitHub Pages should use the existing Actions deployment source.

Cloudflare Pages watches the configured production branch through its GitHub integration. GitHub’s built-in token ordinarily suppresses subsequent Actions runs caused by a push, so a direct article push explicitly dispatches the existing `deploy-github-pages.yml`. Merging an article PR through GitHub uses the normal push trigger. A rejected direct push falls back to a PR when the base is still current. If the base moved during the run, retry so the catalog is validated against the newest version.

## Beginner to advanced

| Concept | How it works here |
| --- | --- |
| **GitHub Actions** | GitHub runs repository automation from files under `.github/workflows/`. A workflow is the whole process, from an event to its final result. |
| **YAML** | Indentation defines nesting. A mapping uses named keys such as `jobs`, and a sequence uses dashes, such as the ordered list under `steps`. Use spaces and quote values where scalar types matter. |
| **`workflow_dispatch`** | A manual event and UI form. `inputs` supplies values with declared types, such as a checkbox, string, or choice list. |
| **Runner, job, step, action** | The runner is the temporary Ubuntu machine. A job groups steps that share its checkout and filesystem. A `run` step executes commands. A `uses` step invokes an action or, at job level, a reusable workflow. |
| **Environment variables** | The reusable workflow assigns every article value to an environment variable, which Python reads with `os.getenv`. The shell command is fixed and never constructs executable code from the title or description. |
| **Permissions and secrets** | GitHub issues a short-lived repository token. Permissions limit its operations. Checkout uses its credentials to push and the CLI receives it through an environment variable. No PAT, external database, or external CMS is required. |
| **Python and JSON** | `json.loads` reads the catalog into a list of dictionaries. The script validates the existing records, copies the catalog, applies the requested operation, validates the result, and replaces the file only after writing valid JSON to a sibling temporary file. |
| **Validation** | Bad dates, missing required fields, invalid platforms, unsafe URL schemes and duplicate identities produce errors. Unknown fields on existing articles survive edits. The browser renders strings with `textContent` and checks external URLs before using them. |
| **Automated testing** | Unit tests cover individual rules. A subprocess test runs the same CLI as the workflows and verifies a full publish, edit, and delete sequence in a temporary catalog. The portfolio QA checks existing navigation, layout, and contact form invariants. |
| **Git commit and push** | Only `articles.json` is staged. A commit records the catalog revision locally, and push updates the server branch. Non-fast-forward protection prevents overwriting a newer head. |
| **Concurrency** | All operations share a group so only one runs at a time. GitHub may replace an older pending run when another is queued. For bulk edits, dispatch the next operation after the previous one finishes. |
| **CI/CD** | Validation and tests are continuous integration. The host publishing the resulting static files is continuous deployment. The Git commit is the record connecting both stages. |
| **Static SEO** | The archive provides a descriptive title, description, canonical URL, and social metadata in initial HTML. The catalog renders client-side. Original publication URLs retain the article text and its publication metadata. |

## Verification and debugging

From the repository root with Python 3.12 and Node 20 or newer:

```sh
python -m unittest discover -s scripts -p test_manage_articles.py -v
python scripts/manage_articles.py check
node scripts/portfolio_qa.mjs
node --check articles.js
python -m http.server 8000
```

Open `http://localhost:8000/articles/` and the homepage. Run three manual workflows with a test catalog on a temporary branch and Dry run enabled, or use an actual article you intend to publish for an end-to-end production check. After Publish, verify ordering, feature status, link, thumbnail and filters. After Edit, verify the changed fields and stable ID/slug. After Delete, verify the article disappears and unrelated entries are preserved. Test the deploy path with a direct push or a merged article PR.

- **Run workflow is missing.** Check the default branch and whether you have write access.
- **Validation failed.** Open the failed step. Check ISO date format, URL scheme, duplicate records and the identifier. Run the catalog check locally.
- **Push or PR failed.** Check whether the base moved, review branch and repository policy, and confirm the Actions PR setting. If a bot branch was created, its name appears in the push log.
- **GitHub Pages did not update.** Check the deployment dispatch step and the existing GitHub Pages workflow. After a successful catalog commit, you can run that deployment workflow manually.
- **Cloudflare Pages did not update.** In Cloudflare’s deployment history, check the production branch, deployed commit and build log.
- **Cards did not appear.** Check the host’s `articles.json` response. Use an HTTP server locally. Browser fetch from a file URL may be blocked.

## Rollback and interview practice

Find the content commit in the branch history and revert it, preferably through a PR when protection requires review. Check the diff before merging so later edits are preserved. A normal authorized push or merge triggers deployment. For an accidental deletion, reverting restores the original ID and slug.

Interview prompt: explain what happens from clicking **Run workflow** to seeing the new card. Then explain why the input is passed through the environment, why a successful push can fail to start a second workflow, how concurrent edits are protected, and how to recover if the catalog commit succeeds but deployment fails.
