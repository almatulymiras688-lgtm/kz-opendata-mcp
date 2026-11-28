# Publishing

## Releases (GitHub + PyPI)

1. Bump `version` in `pyproject.toml`, `src/kz_opendata_mcp/__init__.py` and `server.json`, add a section to `CHANGELOG.md` and a file `.github/release-notes/vX.Y.Z.md`.
2. Run the **Release** workflow (Actions → Release → Run workflow) with the tag `vX.Y.Z`, or push that tag.
3. The workflow builds the package, creates the GitHub release with the wheel and sdist, and uploads them to PyPI.

### One-time PyPI setup (trusted publishing, no tokens)

1. Create an account on [pypi.org](https://pypi.org/account/register/) and turn on two-factor authentication.
2. Open [Your account → Publishing](https://pypi.org/manage/account/publishing/) and add a **pending publisher** (GitHub tab):
   - PyPI project name: `kz-opendata-mcp`
   - Owner: `almatulymiras688-lgtm`
   - Repository name: `kz-opendata-mcp`
   - Workflow name: `release.yml`
   - Environment name: `pypi`
3. The first successful Release run creates the project on PyPI.

## Official MCP Registry

The registry lists the PyPI package. PyPI ownership is checked through the
`mcp-name: io.github.almatulymiras688-lgtm/kz-opendata-mcp` line at the top of `README.md`,
which ends up in the package description on PyPI.

The **Publish to MCP Registry** workflow (`.github/workflows/registry.yml`) does this automatically after every successful Release run, using GitHub OIDC (no tokens). It can also be run by hand from the Actions tab.

To publish from your own computer instead:

```bash
brew install mcp-publisher        # or download it from github.com/modelcontextprotocol/registry/releases
mcp-publisher login github        # opens a browser to sign in as almatulymiras688-lgtm
mcp-publisher publish             # reads server.json in the repository root
```

Check: https://registry.modelcontextprotocol.io/v0/servers?search=kz-opendata-mcp

## awesome-mcp-servers

Suggested entry for [punkpeye/awesome-mcp-servers](https://github.com/punkpeye/awesome-mcp-servers), section **Data Science Tools** (or **Other Tools and Integrations**), keeping the alphabetical order:

```markdown
- [almatulymiras688-lgtm/kz-opendata-mcp](https://github.com/almatulymiras688-lgtm/kz-opendata-mcp) 🐍 ☁️ 🏠 - Search, query and aggregate ~4000 datasets from Kazakhstan's open government data portal data.egov.kz (schools, healthcare, budgets, regions). No API key needed.
```

🐍 = Python, ☁️ = can run as a remote service, 🏠 = runs locally.
