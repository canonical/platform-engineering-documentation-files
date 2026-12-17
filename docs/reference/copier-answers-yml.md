# Variables used by Copier

The variables defined in `copier.yml` provide the ability to customize
the files in this solution based on the downstream repository. 
These variables are prompted during `copier copy` and stored in the downstream
repository's `.copier-answers.yml`.

## Core identity

| Variable | Type | Default | Help | Used in |
|---|---|---|---|---|
| `project` | `str` | `"Project"` | Official name of your project or product (for example, "Ubuntu Server") | `docs/conf.py` |
| `author` | `str` | `"Canonical Ltd."` | Author name used in the copyright footer | `docs/conf.py` |

## URLs & community

| Variable | Type | Default | Help | Used in |
|---|---|---|---|---|
| `product_page` | `str` | `""` | Documentation home page URL without the `https://` prefix; links the project name in the header (for example, `canonical.com/my-project/docs`). Leave empty to link to the documentation root instead. | `docs/conf.py` |
| `link1_name` | `str` | `""` | Display name for the first additional header link (for example, `Charmhub`). Requires `link1_URL` to render; leave both empty to omit the link. | `docs/conf.py` |
| `link1_URL` | `str` | `""` | Full URL for the first additional header link (for example, `https://charmhub.io/my-charm`). Requires `link1_name` to render. | `docs/conf.py` |
| `link2_name` | `str` | `""` | Display name for the second additional header link. Requires `link2_URL` to render; leave both empty to omit the link. | `docs/conf.py` |
| `link2_URL` | `str` | `""` | Full URL for the second additional header link. Requires `link2_name` to render. | `docs/conf.py` |
| `mattermost` | `str` | `""` | Your Mattermost channel URL. Leave empty if none. | `docs/conf.py` |
| `matrix` | `str` | `""` | Your Matrix channel URL. Leave empty if none. | `docs/conf.py` |
| `github_url` | `str` | `""` | GitHub repository URL for "Edit on GitHub" links and issue reporting. Leave empty to hide the feedback button and edit links. | `docs/conf.py` |
| `repo_default_branch` | `str` | `"main"` | Default branch name of your repository | `docs/conf.py` |
| `repo_folder` | `str` | `"/docs/"` | Path to the docs folder within your repository | `docs/conf.py` |

## Branding

| Variable | Type | Default | Help | Used in |
|---|---|---|---|---|
| `ogp_image` | `str` | `"https://assets.ubuntu.com/v1/cc828679-docs_illustration.svg"` | URL for the social preview (Open Graph) image | `docs/conf.py` |
| `html_favicon` | `str` | `""` | Path or URL for a custom favicon (for example, `_static/favicon.png`). Leave empty to use the default Canonical favicon (`https://assets.ubuntu.com/v1/49a1a858-favicon-32x32.png`). | `docs/conf.py` |

## License

| Variable | Type | Default | Help | Used in |
|---|---|---|---|---|
| `license_name` | `str` | `""` | SPDX license identifier for your project (for example, `Apache-2.0`, `GPL-3.0`) | `docs/conf.py` |
| `license_url` | `str` | `""` | Direct URL to your project's license statement | `docs/conf.py` |

## Features

| Variable | Type | Default | Help | Used in |
|---|---|---|---|---|
| `llms_txt_description` | `str` | `""` | Short description for `llms.txt` | `docs/conf.py` |
| `linkcheck_timeout` | `int` | `30` | Seconds to wait for each link check request. Lower = faster, higher = fewer timeouts. | `docs/conf.py` |

## Read the Docs

| Variable | Type | Default | Help | Used in |
|---|---|---|---|---|
| `docs_host` | `str` | `"canonical.com"` | Domain where your docs are hosted. Choose `canonical.com` or `documentation.ubuntu.com`. Determines how `ogp_site_url` and `html_baseurl` are formatted. | `docs/conf.py` |
| `rtd_slug` | `str` | `""` | Read the Docs project slug (needed for both `documentation.ubuntu.com` and `canonical.com` domains). Leave empty otherwise. | `docs/conf.py` |
| `old_domain` | `str` | `""` | Old Read the Docs domain to redirect from (for example, `canonical-discourse-k8s-charm.readthedocs-hosted.com`). Leave empty to skip link rewriting. | `docs/_static/js/overwrite_links.js` |
| `new_domain` | `str` | `""` | New canonical.com domain path to redirect to (for example, `canonical.com/juju/docs/charm`). Leave empty to skip link rewriting. | `docs/_static/js/overwrite_links.js` |
