# Publish the website

The Next.js website lives in `web/`. Run `cd web`, then `npm ci` and `npm run dev` to preview at `http://localhost:3000`. Run `npm run build` to generate the static export in `web/out/`. The Pages workflow supplies `PAGES_BASE_PATH` for the repository URL. Set it to an empty string for a custom domain at the root.

The Pages workflow publishes `web/out/`.

## Enable Pages

In the repository’s GitHub settings, open **Pages** and select **GitHub Actions** as the source. The [Pages workflow](.github/workflows/pages.yml) publishes on pushes to `main` or `master`, version tags, and manual runs. The deployment URL appears in the workflow run.

## Release a version

Update `VERSION`, the package version in `pyproject.toml`, plugin manifests, and the version shown in `web/content.html` and `web/package.json`. Commit the intended release files first. For the current version, create and push the annotated tag with

```sh
git tag -a v0.1.0 -m "Design Factory v0.1.0"
git push origin HEAD
git push origin v0.1.0
```

The workflow checks that the tag matches `VERSION` at the tagged commit. For local preview, use `cd web && npm run dev`.
