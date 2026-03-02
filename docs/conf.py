# Sphinx configuration for v0 documentation

project = "v0"
copyright = "2026, Xun Tang"
author = "Xun Tang"
version = "0.0.1"
release = "0.0.1"

# Extensions
extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.intersphinx",
    "sphinx.ext.autosectionlabel",
    "sphinx.ext.linkcode",
    "sphinx.ext.mathjax",
    "sphinx_copybutton",
    "sphinx_design",
]

# MyST settings
myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "fieldlist",
    "tasklist",
]
myst_heading_anchors = 3

# Source settings
source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}
master_doc = "index"

# autosectionlabel: prefix labels with document name to avoid collisions
autosectionlabel_prefix_document = True
# Only label h1 to avoid collisions
autosectionlabel_maxdepth = 1

# Theme — Furo (content-first, light/dark, clean sidebar)
html_theme = "furo"
html_theme_options = {
    "source_repository": "",
    "source_branch": "main",
    "source_directory": "v0/docs/",
    "navigation_with_keys": True,
    "top_of_page_buttons": ["view"],
}
html_title = "v0"
html_static_path = ["_static"]
html_css_files = ["custom.css"]

# Intersphinx (link to Python docs)
intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
}

# Exclude patterns
exclude_patterns = [
    "_build",
    "Thumbs.db",
    ".DS_Store",
]

# Copy llms.txt as a raw file to the site root
html_extra_path = ["llms.txt"]

# Math
mathjax_path = "https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"


# linkcode: "View source" links to GitHub
_GITHUB_URL = ""
_BRANCH = "main"


def linkcode_resolve(domain: str, info: dict) -> str | None:
    """Resolve a Python object to a GitHub source link."""
    if domain != "py":
        return None
    module = info.get("module", "")
    if not module.startswith("v0c"):
        return None
    # Convert module path to file path
    filepath = module.replace(".", "/") + ".py"
    return f"{_GITHUB_URL}/blob/{_BRANCH}/{filepath}"
