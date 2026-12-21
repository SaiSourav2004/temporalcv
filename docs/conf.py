"""
Sphinx configuration for temporalcv documentation.

This configuration follows best practices from NumPy, SciPy, and scikit-learn.
"""

import os
import sys

# Add source to path for autodoc
sys.path.insert(0, os.path.abspath("../src"))

# -- Project information -----------------------------------------------------

project = "temporalcv"
copyright = "2025, Brandon Behring"
author = "Brandon Behring"
release = "2.4.0"
# The short X.Y form, derived from ``release`` so that this file needs one edit
# at a release. Sphinx's EPUB3 builder warns when ``version`` is empty, and the
# documentation host builds EPUB with warnings as errors.
version = ".".join(release.split(".")[:2])

# -- General configuration ---------------------------------------------------

extensions = [
    "sphinx.ext.autodoc",  # Auto-generate from docstrings
    "sphinx.ext.napoleon",  # NumPy docstring parsing (MUST come before typehints)
    "sphinx_autodoc_typehints",  # Better type hint rendering
    "sphinx.ext.intersphinx",  # Link to numpy/scipy/sklearn docs
    "sphinx.ext.viewcode",  # Source code links
    "sphinx.ext.mathjax",  # Math rendering
    "myst_parser",  # Keep existing .md files
    "sphinx_copybutton",  # Copy button for code blocks
    "sphinxcontrib.mermaid",  # Flowchart diagrams
    "sphinx_design",  # Cards, grids, tabs for better layout
    "sphinx_gallery.gen_gallery",  # Auto-generate example gallery
]

# Napoleon settings (enables auto-linking in See Also)
napoleon_numpy_docstring = True
napoleon_google_docstring = False
napoleon_include_init_with_doc = True
napoleon_include_private_with_doc = False
napoleon_include_special_with_doc = True
napoleon_use_admonition_for_examples = True
napoleon_use_admonition_for_notes = True
napoleon_use_admonition_for_references = False
napoleon_use_ivar = False
napoleon_use_param = True
napoleon_use_rtype = True
napoleon_preprocess_types = True  # Auto-link types in Params/Returns
napoleon_type_aliases = {
    "ArrayLike": "numpy.typing.ArrayLike",
    "NDArray": "numpy.ndarray",
}

# Autodoc settings
autodoc_typehints = "description"
autodoc_member_order = "bysource"
autodoc_default_options = {
    "members": True,
    "undoc-members": True,
    "show-inheritance": True,
    "inherited-members": False,
}

# Type hints settings
typehints_fully_qualified = False
always_document_param_types = True
typehints_document_rtype = True

# Intersphinx (enables external package linking)
intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable/", None),
    "scipy": ("https://docs.scipy.org/doc/scipy/", None),
    "sklearn": ("https://scikit-learn.org/stable/", None),
    "pandas": ("https://pandas.pydata.org/docs/", None),
}

# MyST parser settings (for .md files)
myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "dollarmath",
    "fieldlist",
    "substitution",
    "tasklist",
]
myst_heading_anchors = 3

# Source settings
source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}
master_doc = "index"
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store", "audits", "plans"]

# -- Options for HTML output -------------------------------------------------

html_theme = "furo"
html_title = "temporalcv"
html_theme_options = {
    "light_css_variables": {
        "color-brand-primary": "#2563eb",
        "color-brand-content": "#2563eb",
    },
    "dark_css_variables": {
        "color-brand-primary": "#60a5fa",
        "color-brand-content": "#60a5fa",
    },
    "sidebar_hide_name": False,
    "navigation_with_keys": True,
    "top_of_page_button": "edit",
    "source_repository": "https://github.com/brandon-behring/temporalcv",
    "source_branch": "main",
    "source_directory": "docs/",
}
html_static_path = ["_static"]

# -- Options for LaTeX output ------------------------------------------------

# XeLaTeX, because the pages use Greek letters, mathematical symbols, box drawing and
# emoji, which pdfLaTeX cannot set (#73). The fonts are Sphinx's defaults for XeLaTeX
# (GNU FreeFont), whose upright faces cover every character but the emoji. Two changes:
# - FreeMono's oblique faces lack box drawing, which code comments use, so the italic
#   monospace is upright FreeMono slanted by fontspec.
# - Emoji are set in the monochrome Noto Emoji font that TeX Live ships
#   (texlive-fonts-extra), in every face. Noto Emoji has no STOP SIGN, so U+1F6D1 is
#   set as NO ENTRY (U+26D4). Each replacement uses \char, so that an active character
#   never expands into itself.
# Check a build with: grep -c '^!' temporalcv.log; grep -c 'Missing character' temporalcv.log
latex_engine = "xelatex"
_LATEX_FONTS = r"""
\setmainfont{FreeSerif}[
  Extension      = .otf,
  UprightFont    = *,
  ItalicFont     = *Italic,
  BoldFont       = *Bold,
  BoldItalicFont = *BoldItalic
]
\setsansfont{FreeSans}[
  Extension      = .otf,
  UprightFont    = *,
  ItalicFont     = *Oblique,
  BoldFont       = *Bold,
  BoldItalicFont = *BoldOblique,
]
\setmonofont{FreeMono}[Scale=0.9,
  Extension          = .otf,
  UprightFont        = *,
  ItalicFont         = *,
  ItalicFeatures     = {FakeSlant=0.2},
  BoldFont           = *Bold,
  BoldItalicFont     = *Bold,
  BoldItalicFeatures = {FakeSlant=0.2},
]
"""
_LATEX_EMOJI = {
    "\u2705": "2705",  # WHITE HEAVY CHECK MARK
    "\u274c": "274C",  # CROSS MARK
    "\u26a0": "26A0",  # WARNING SIGN
    "\U0001f4ca": "1F4CA",  # BAR CHART
    "\U0001f4c8": "1F4C8",  # CHART WITH UPWARDS TREND
    "\U0001f4c9": "1F4C9",  # CHART WITH DOWNWARDS TREND
    "\U0001f50d": "1F50D",  # LEFT-POINTING MAGNIFYING GLASS
    "\U0001f504": "1F504",  # ANTICLOCKWISE DOWNWARDS AND UPWARDS OPEN CIRCLE ARROWS
    "\U0001f6ab": "1F6AB",  # NO ENTRY SIGN
    "\U0001f6d1": "26D4",  # OCTAGONAL SIGN, set as NO ENTRY
}
latex_elements = {
    "papersize": "letterpaper",
    "pointsize": "10pt",
    "fontpkg": _LATEX_FONTS,
    "preamble": "\n".join(
        [
            r"\usepackage{newunicodechar}",
            r"\newfontfamily\tcvemoji{NotoEmoji-Regular.ttf}",
            *(
                rf'\newunicodechar{{{char}}}{{{{\tcvemoji\char"{code}}}}}'
                for char, code in _LATEX_EMOJI.items()
            ),
        ]
    ),
}

# -- Copybutton settings -----------------------------------------------------

copybutton_prompt_text = r">>> |\.\.\. |\$ |In \[\d*\]: | {2,5}\.\.\.: | {5,8}: "
copybutton_prompt_is_regexp = True

# -- Mermaid settings --------------------------------------------------------

mermaid_version = "10.6.1"  # Stable version with good flowchart support
mermaid_init_js = """
mermaid.initialize({
    startOnLoad: true,
    theme: 'default',
    flowchart: {
        useMaxWidth: true,
        htmlLabels: true,
        curve: 'basis'
    }
});
"""

# -- Suppress warnings -------------------------------------------------------

suppress_warnings = [
    "myst.header",
    "toc.not_included",  # Internal planning/knowledge docs not in toctree
    "docutils",  # Transition issues in internal docs
    "ref.python",  # Duplicate object warnings from autodoc
]

# -- Sphinx Gallery settings -------------------------------------------------

sphinx_gallery_conf = {
    # Path to example scripts
    "examples_dirs": ["../examples"],
    # Where to save gallery generated output
    "gallery_dirs": ["auto_examples"],
    # Pattern to identify example files
    "filename_pattern": r"/(0[0-9]|1[0-9]|2[0-9])_",  # Match 00-29
    # Ignore pattern (failure cases still show but with warning thumbnails)
    "ignore_pattern": r"__init__\.py",
    # Directory for example thumbnails
    "backreferences_dir": "gen_modules/backreferences",
    # Generate mini-galleries in API docs
    "doc_module": ("temporalcv",),
    # Show memory usage
    "show_memory": False,
    # Show download links
    "download_all_examples": True,
    # Thumbnail size
    "thumbnail_size": (400, 280),
    # Default thumbnail for examples without plots
    "default_thumb_file": None,  # Uses sphinx-gallery default
    # Sort examples by file name
    "within_subsection_order": "FileNameSortKey",
    # Capture stderr
    "capture_repr": ("_repr_html_", "__repr__"),
    # Show signature in mini-galleries
    "show_signature": True,
    # Reference label format
    "reference_url": {
        "temporalcv": None,
    },
    # Remove config comments from example scripts
    "remove_config_comments": True,
    # Minimum reported time
    "min_reported_time": 1,
    # Subsection order (categories)
    "subsection_order": [
        "../examples",
    ],
}
