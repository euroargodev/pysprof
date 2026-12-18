

# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

import datetime
from pathlib import Path
import sys 

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'pysprof'
copyright = "2026-%s, Pysprof Developers" % datetime.datetime.now().year
author = "Pysprof Developers"
release = '0.1.0'

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration


# numpydoc: do not list methods a second time in a summary table (autodoc :members: does it)
numpydoc_show_class_members = False

sys.path.append(str(Path('_ext').resolve()))

extensions = ['sphinx.ext.autodoc', 'numpydoc', 'matsprof']


exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']


# -- Options for HTML output -------------------------------------------------
html_theme = 'sphinx_book_theme'
html_theme_options = {
    "repository_url": "https://github.com/euroargodev/pysprof",
    "use_repository_button": True,
}